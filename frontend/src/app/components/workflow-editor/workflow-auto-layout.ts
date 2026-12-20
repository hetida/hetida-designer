import { IOTypeOption } from 'hetida-flowchart';
import { Connector } from 'src/app/model/connector';
import { IOConnector } from 'src/app/model/io-connector';
import { Link } from 'src/app/model/link';
import { Operator } from 'src/app/model/operator';
import { Position } from 'src/app/model/position';
import { Vertex } from 'src/app/model/vertex';
import { WorkflowContent } from 'src/app/model/workflow-content';

/*
 * Sizes of the elements as the flowchart draws them, see FlowchartComponentConverter in
 * libs/hetida-flowchart. Positions are the top left corners of the operator bodies and of the
 * workflow input and output boxes.
 */
const OPERATOR_WIDTH = 360;
const OPERATOR_HEADER_HEIGHT = 50;
const IO_HEIGHT = 20;
const IO_PADDING = 10;
const IO_ROW_HEIGHT = IO_HEIGHT + IO_PADDING;
const FIRST_IO_ROW_Y = OPERATOR_HEADER_HEIGHT + IO_PADDING;
// drawn below the ios of an operator with optional inputs
const OPTIONAL_FIELDS_BAR_HEIGHT = 20;
// the labels of operator inputs and outputs stick out of the operator body
const IO_LABEL_OVERHANG = 20;
// the value of a constant input widens the label of the input to the left
const CONSTANT_LABEL_OVERHANG = 110;
// Workflow inputs and outputs are placed in the row of their operator input or output, at the
// same offsets as when the io dialog is saved (TransformationActionService._updateIoItemPosition).
const WORKFLOW_INPUT_OFFSET_X = -250;
const WORKFLOW_OUTPUT_OFFSET_X = 450;
const WORKFLOW_IO_WIDTH = 180;
// A link is drawn from the tip of the triangle of the operator output to just before the
// triangle of the operator input.
const LINK_START_X = OPERATOR_WIDTH + 10;
const LINK_END_X = -10;

/*
 * Spacing of the layout. All sizes above are multiples of the grid, so every element ends up on
 * the small grid drawn by the flowchart, which is also a multiple of the grid that dragged
 * elements snap to (5).
 */
const GRID = 10;
// between the elements of neighbouring layers, i.e. the length of most links
const LAYER_GAP = 100;
// between the operators of one layer
const NODE_GAP = 40;
// between parts of the workflow that are not linked to each other
const PART_GAP = 80;
// the room reserved for a link where it passes a layer between its operators
const DUMMY_HEIGHT = 40;

/*
 * Weights for the vertical placement: links are pulled towards horizontal, and the dummy nodes of
 * a link spanning several layers much harder onto its straight line.
 */
const LINK_WEIGHT = 1;
const LINE_WEIGHT = 100;
// keeps nodes without links in place, too small to matter for the others
const ANCHOR_WEIGHT = 0.001;

const MAX_ORDERING_SWEEPS = 24;
const MAX_PLACEMENT_ROUNDS = 2000;
const PLACEMENT_TOLERANCE = 0.001;

interface OperatorGeometry {
  height: number;
  /** row of each shown input, by connector id */
  inputRows: Map<string, number>;
  /** row of each output, by connector id */
  outputRows: Map<string, number>;
  /** how far the drawn operator and its workflow inputs reach left of its position */
  leftExtent: number;
  /** how far the drawn operator and its workflow outputs reach right of its position */
  rightExtent: number;
}

/** A link between two operators, by operator index */
interface OperatorEdge {
  source: number;
  target: number;
  sourcePortY: number;
  targetPortY: number;
}

/**
 * A node of the layered graph of one part of the workflow: an operator, or a dummy node in a
 * layer that a link passes between its operators.
 */
interface LayoutNode {
  /** index into the operators, null for a dummy node */
  operator: number | null;
  layer: number;
  height: number;
}

/** A piece of a link from one layer to the next, by node index */
interface Segment {
  source: number;
  target: number;
  sourcePortY: number;
  targetPortY: number;
}

/** A link between two operators, by node index, with the dummy nodes of the layers it passes */
interface LayoutLink extends Segment {
  dummies: number[];
}

interface LayeredGraph {
  nodes: LayoutNode[];
  links: LayoutLink[];
  segments: Segment[];
  layerCount: number;
}

/**
 * Arranges a workflow as a layered (Sugiyama-style) drawing from left to right.
 *
 * Workflows are directed acyclic graphs of operators. Each operator gets a layer by the longest
 * path of links leading to it, so every link goes from left to right; an operator without
 * incoming links moves right next to the first operator it feeds. A link spanning several layers
 * gets a dummy node in each layer in between, which reserves room for it. The order within the
 * layers is found by barycenter sweeps that reduce link crossings, then the operators are placed
 * vertically, with their heights given by their inputs and outputs, so that the links are as
 * straight as possible and pass through the room reserved for them, without the operators
 * overlapping.
 *
 * Workflow inputs are placed left of the operator input they feed, workflow outputs right of
 * the operator output they come from, both in the row of that input or output. Parts of the
 * workflow that are not linked to each other are laid out separately and stacked. The bend
 * points of all links are removed, so links are drawn straight. The drawing starts at the top
 * left corner of the current one and keeps to the grid of the editor, and laying out the result
 * again leaves it as it is.
 *
 * The given content is not changed.
 */
export function autoLayoutWorkflowContent(
  content: WorkflowContent
): WorkflowContent {
  const operators = content.operators;
  const geometries = operators.map(operator =>
    operatorGeometry(operator, content)
  );
  const origin = drawingOrigin(content, geometries);
  const edges = acyclicEdges(
    operators.length,
    operatorEdges(content, geometries)
  );

  const positions = new Map<string, Position>();
  let partTop: number | null = null;
  for (const part of connectedParts(operators, edges)) {
    const graph = layeredGraph(part, geometries, edges);
    const layerXs = layerPositions(graph, geometries);
    const ys = placeVertically(graph, orderLayers(graph), layerXs);

    // The operators of the first part start at the top of the drawing. Any further part starts
    // below everything of the part above it, including the room reserved for its links.
    const operatorYs = ys.filter(
      (_, node) => graph.nodes[node].operator !== null
    );
    const offsetY =
      partTop === null
        ? origin.y - Math.min(...operatorYs)
        : partTop - Math.min(...ys);

    graph.nodes.forEach((node, index) => {
      if (node.operator !== null) {
        positions.set(operators[node.operator].id, {
          x: origin.x + layerXs[node.layer],
          y: ys[index] + offsetY
        });
      }
    });
    const partBottom = Math.max(
      ...graph.nodes.map((node, index) => ys[index] + node.height)
    );
    partTop = partBottom + offsetY + PART_GAP;
  }

  return arrangedContent(content, geometries, positions);
}

/** Size of the drawn operator and where its inputs and outputs are */
function operatorGeometry(
  operator: Operator,
  content: WorkflowContent
): OperatorGeometry {
  const shownInputs = operator.inputs.filter(isShownInput);
  const hasOptionalInputs = operator.inputs.some(
    input => input.type === IOTypeOption.OPTIONAL
  );
  const rowCount = Math.max(shownInputs.length, operator.outputs.length);

  const inputRows = new Map(shownInputs.map((input, row) => [input.id, row]));
  const feedsShownInput = (io: { operator_id: string; connector_id: string }) =>
    io.operator_id === operator.id && inputRows.has(io.connector_id);
  const hasWorkflowInputs = content.inputs.some(
    input => isShownWorkflowIo(input) && feedsShownInput(input)
  );
  const hasConstants = content.constants.some(feedsShownInput);
  const hasWorkflowOutputs = content.outputs.some(
    output => isShownWorkflowIo(output) && output.operator_id === operator.id
  );

  let leftExtent = IO_LABEL_OVERHANG;
  if (hasWorkflowInputs) {
    leftExtent = -WORKFLOW_INPUT_OFFSET_X;
  } else if (hasConstants) {
    leftExtent = CONSTANT_LABEL_OVERHANG;
  }

  return {
    height:
      OPERATOR_HEADER_HEIGHT +
      rowCount * IO_ROW_HEIGHT +
      IO_PADDING +
      (hasOptionalInputs ? OPTIONAL_FIELDS_BAR_HEIGHT : 0),
    inputRows,
    outputRows: new Map(
      operator.outputs.map((output, row) => [output.id, row])
    ),
    leftExtent,
    rightExtent: hasWorkflowOutputs
      ? WORKFLOW_OUTPUT_OFFSET_X + WORKFLOW_IO_WIDTH
      : OPERATOR_WIDTH + IO_LABEL_OVERHANG
  };
}

/** The flowchart hides optional inputs that are not exposed. */
function isShownInput(input: Connector): boolean {
  return input.type !== IOTypeOption.OPTIONAL || input.exposed === true;
}

/** The flowchart only draws named workflow inputs and outputs. */
function isShownWorkflowIo(io: IOConnector): boolean {
  return io.name !== '' && io.name !== null && io.name !== undefined;
}

/** y of the middle of an input or output row, relative to the operator */
function rowY(row: number): number {
  return FIRST_IO_ROW_Y + row * IO_ROW_HEIGHT + IO_HEIGHT / 2;
}

/** Top left corner of the current drawing, on the grid */
function drawingOrigin(
  content: WorkflowContent,
  geometries: OperatorGeometry[]
): Position {
  const corners: Position[] = [
    ...content.operators.map((operator, index) => ({
      x: operator.position.x - geometries[index].leftExtent,
      y: operator.position.y
    })),
    ...[...content.inputs, ...content.outputs]
      .filter(isShownWorkflowIo)
      .map(io => io.position)
  ];
  if (corners.length === 0) {
    return { x: 0, y: 0 };
  }
  return {
    x: Math.floor(Math.min(...corners.map(corner => corner.x)) / GRID) * GRID,
    y: Math.floor(Math.min(...corners.map(corner => corner.y)) / GRID) * GRID
  };
}

/** The links between operators, links from or to the workflow itself are left out */
function operatorEdges(
  content: WorkflowContent,
  geometries: OperatorGeometry[]
): OperatorEdge[] {
  const indexById = new Map(
    content.operators.map((operator, index) => [operator.id, index])
  );
  const edges: OperatorEdge[] = [];
  for (const link of content.links) {
    const source = indexById.get(link.start.operator);
    const target = indexById.get(link.end.operator);
    if (source === undefined || target === undefined) {
      continue;
    }
    edges.push({
      source,
      target,
      sourcePortY: rowY(
        geometries[source].outputRows.get(link.start.connector.id) ?? 0
      ),
      targetPortY: rowY(
        geometries[target].inputRows.get(link.end.connector.id) ?? 0
      )
    });
  }
  return edges;
}

/**
 * The edges without those closing a cycle.
 *
 * The backend refuses workflows with cycles, so this only keeps the layout from failing on
 * content that is not valid anyway.
 */
function acyclicEdges(
  nodeCount: number,
  edges: OperatorEdge[]
): OperatorEdge[] {
  const NEW = 0;
  const ON_PATH = 1;
  const DONE = 2;
  const state = new Array<number>(nodeCount).fill(NEW);
  const kept: OperatorEdge[] = [];
  const visit = (node: number) => {
    state[node] = ON_PATH;
    for (const edge of edges.filter(candidate => candidate.source === node)) {
      if (state[edge.target] === ON_PATH) {
        continue;
      }
      kept.push(edge);
      if (state[edge.target] === NEW) {
        visit(edge.target);
      }
    }
    state[node] = DONE;
  };
  for (let node = 0; node < nodeCount; node++) {
    if (state[node] === NEW) {
      visit(node);
    }
  }
  return edges.filter(edge => kept.includes(edge));
}

/**
 * Operator indices of the parts of the workflow which are not linked to each other, in the
 * order they currently have from top to bottom.
 */
function connectedParts(
  operators: Operator[],
  edges: OperatorEdge[]
): number[][] {
  const partOf = operators.map((_, index) => index);
  const find = (node: number): number =>
    partOf[node] === node ? node : (partOf[node] = find(partOf[node]));
  for (const edge of edges) {
    partOf[find(edge.source)] = find(edge.target);
  }

  const parts = new Map<number, number[]>();
  operators.forEach((_, index) => {
    const root = find(index);
    parts.set(root, [...(parts.get(root) ?? []), index]);
  });

  const top = (part: number[]) =>
    Math.min(...part.map(index => operators[index].position.y));
  const left = (part: number[]) =>
    Math.min(...part.map(index => operators[index].position.x));
  return [...parts.values()].sort(
    (a, b) => top(a) - top(b) || left(a) - left(b) || a[0] - b[0]
  );
}

/**
 * Longest path layering: each operator is one layer right of the rightmost operator linked to
 * it. Operators without incoming links then move right next to the first operator they feed,
 * instead of all waiting in the first layer.
 */
function assignLayers(
  part: number[],
  edges: OperatorEdge[]
): Map<number, number> {
  const predecessors = (node: number) =>
    edges.filter(edge => edge.target === node).map(edge => edge.source);
  const successors = (node: number) =>
    edges.filter(edge => edge.source === node).map(edge => edge.target);

  const layers = new Map<number, number>();
  const layerOf = (node: number): number => {
    if (!layers.has(node)) {
      layers.set(
        node,
        Math.max(0, ...predecessors(node).map(pred => layerOf(pred) + 1))
      );
    }
    return layers.get(node);
  };
  part.forEach(layerOf);

  for (const node of part) {
    const nextLayers = successors(node).map(succ => layers.get(succ));
    if (predecessors(node).length === 0 && nextLayers.length > 0) {
      layers.set(node, Math.min(...nextLayers) - 1);
    }
  }
  return layers;
}

/** The layered graph of one part, with dummy nodes for links spanning several layers */
function layeredGraph(
  part: number[],
  geometries: OperatorGeometry[],
  allEdges: OperatorEdge[]
): LayeredGraph {
  const edges = allEdges.filter(edge => part.includes(edge.source));
  const layers = assignLayers(part, edges);

  const nodes: LayoutNode[] = part.map(operator => ({
    operator,
    layer: layers.get(operator),
    height: geometries[operator].height
  }));
  const nodeOf = new Map(part.map((operator, index) => [operator, index]));

  const links: LayoutLink[] = [];
  const segments: Segment[] = [];
  for (const edge of edges) {
    const link: LayoutLink = {
      source: nodeOf.get(edge.source),
      target: nodeOf.get(edge.target),
      sourcePortY: edge.sourcePortY,
      targetPortY: edge.targetPortY,
      dummies: []
    };
    for (
      let layer = layers.get(edge.source) + 1;
      layer < layers.get(edge.target);
      layer++
    ) {
      nodes.push({ operator: null, layer, height: DUMMY_HEIGHT });
      link.dummies.push(nodes.length - 1);
    }
    links.push(link);

    const passes = [link.source, ...link.dummies, link.target];
    for (let index = 1; index < passes.length; index++) {
      segments.push({
        source: passes[index - 1],
        target: passes[index],
        sourcePortY: index === 1 ? link.sourcePortY : DUMMY_HEIGHT / 2,
        targetPortY:
          index === passes.length - 1 ? link.targetPortY : DUMMY_HEIGHT / 2
      });
    }
  }

  return {
    nodes,
    links,
    segments,
    layerCount: Math.max(...nodes.map(node => node.layer)) + 1
  };
}

/**
 * The order of the nodes within each layer, found by barycenter sweeps that reduce the number of
 * link crossings.
 *
 * Each sweep sorts one layer after the other by the mean position of the linked nodes in the
 * layer before (down sweep) or after it (up sweep), taking into account which input or output of
 * an operator a link is attached to. Nodes without links to that layer keep their place. The
 * order with the fewest crossings wins.
 *
 * The sweeps start from the order in which a depth-first traversal along the links reaches the
 * nodes. So the order does not depend on where the operators were before, and laying out the
 * result again does not change it.
 */
function orderLayers(graph: LayeredGraph): number[][] {
  let order = traversalOrder(graph);
  let best = order;
  let bestCrossings = countCrossings(graph, order);
  for (
    let sweep = 0;
    sweep < MAX_ORDERING_SWEEPS && bestCrossings > 0;
    sweep++
  ) {
    const down = sweep % 2 === 0;
    order = order.map(layer => [...layer]);
    for (let step = 1; step < graph.layerCount; step++) {
      const layer = down ? step : graph.layerCount - 1 - step;
      order[layer] = sortByBarycenter(
        graph,
        order,
        order[layer],
        down ? layer - 1 : layer + 1
      );
    }
    const crossings = countCrossings(graph, order);
    if (crossings < bestCrossings) {
      best = order;
      bestCrossings = crossings;
    }
  }
  return best;
}

/**
 * The nodes of each layer in the order a depth-first traversal reaches them, starting from the
 * operators of the first layer and following the outputs of each node from top to bottom
 */
function traversalOrder(graph: LayeredGraph): number[][] {
  const outgoing = graph.nodes.map(() => [] as Segment[]);
  for (const segment of graph.segments) {
    outgoing[segment.source].push(segment);
  }
  for (const segments of outgoing) {
    segments.sort((a, b) => a.sourcePortY - b.sourcePortY);
  }

  const order = Array.from({ length: graph.layerCount }, (): number[] => []);
  const reached = graph.nodes.map(() => false);
  const visit = (node: number) => {
    if (!reached[node]) {
      reached[node] = true;
      order[graph.nodes[node].layer].push(node);
      outgoing[node].forEach(segment => visit(segment.target));
    }
  };
  graph.nodes
    .map((_, node) => node)
    .sort((a, b) => graph.nodes[a].layer - graph.nodes[b].layer || a - b)
    .forEach(visit);
  return order;
}

/** Position of a node's input or output in the order of its layer */
function portRank(
  graph: LayeredGraph,
  order: number[][],
  node: number,
  portY: number
): number {
  const layoutNode = graph.nodes[node];
  return order[layoutNode.layer].indexOf(node) + portY / layoutNode.height;
}

function sortByBarycenter(
  graph: LayeredGraph,
  order: number[][],
  layer: number[],
  fixedLayer: number
): number[] {
  const barycenters = new Map<number, number>();
  for (const node of layer) {
    const ranks: number[] = [];
    for (const segment of graph.segments) {
      if (
        segment.target === node &&
        graph.nodes[segment.source].layer === fixedLayer
      ) {
        ranks.push(portRank(graph, order, segment.source, segment.sourcePortY));
      } else if (
        segment.source === node &&
        graph.nodes[segment.target].layer === fixedLayer
      ) {
        ranks.push(portRank(graph, order, segment.target, segment.targetPortY));
      }
    }
    if (ranks.length > 0) {
      barycenters.set(
        node,
        ranks.reduce((sum, rank) => sum + rank, 0) / ranks.length
      );
    }
  }

  const movable = layer
    .filter(node => barycenters.has(node))
    .sort(
      (a, b) =>
        barycenters.get(a) - barycenters.get(b) ||
        layer.indexOf(a) - layer.indexOf(b)
    );
  return layer.map(node => (barycenters.has(node) ? movable.shift() : node));
}

function countCrossings(graph: LayeredGraph, order: number[][]): number {
  const segments = graph.segments.map(segment => ({
    layer: graph.nodes[segment.source].layer,
    from: portRank(graph, order, segment.source, segment.sourcePortY),
    to: portRank(graph, order, segment.target, segment.targetPortY)
  }));
  let crossings = 0;
  segments.forEach((a, index) => {
    for (const b of segments.slice(index + 1)) {
      if (a.layer === b.layer && (a.from - b.from) * (a.to - b.to) < 0) {
        crossings++;
      }
    }
  });
  return crossings;
}

/**
 * The y of each node, such that the links are as straight as possible and the nodes of a layer
 * keep their order without overlapping.
 *
 * Links are drawn as straight lines. A link spanning several layers only stays clear of the
 * operators it passes if its line goes through the room reserved for it by its dummy nodes, so
 * these are pulled hard onto the line, which moves the operators at the ends of the link as well.
 * Apart from that, all links are pulled towards horizontal.
 *
 * That is a least squares problem. It is solved one layer at a time, alternating the direction
 * through the layers until nothing moves anymore: given the other layers, the best placement of a
 * layer is an isotonic regression, which the pool adjacent violators algorithm solves exactly.
 * The result is snapped to the grid.
 */
function placeVertically(
  graph: LayeredGraph,
  order: number[][],
  layerXs: number[]
): number[] {
  const ys = new Array<number>(graph.nodes.length).fill(0);
  for (const layer of order) {
    let top = 0;
    for (const node of layer) {
      ys[node] = top;
      top += graph.nodes[node].height + NODE_GAP;
    }
  }

  const linksOf = graph.nodes.map(() => [] as LayoutLink[]);
  for (const link of graph.links) {
    for (const node of [link.source, link.target, ...link.dummies]) {
      linksOf[node].push(link);
    }
  }
  // where the line of a link passes the middle of the layer of a dummy node, as a fraction of
  // the way from its start to its end
  const xOf = (node: number) => layerXs[graph.nodes[node].layer];
  const progress = (link: LayoutLink, dummy: number) =>
    (xOf(dummy) + OPERATOR_WIDTH / 2 - (xOf(link.source) + LINK_START_X)) /
    (xOf(link.target) + LINK_END_X - (xOf(link.source) + LINK_START_X));

  // The least squares terms of a node, given the other layers, combined into one.
  const target = (node: number) => {
    let weight = ANCHOR_WEIGHT;
    let weightedSum = ANCHOR_WEIGHT * ys[node];
    const pull = (termWeight: number, y: number) => {
      weight += termWeight;
      weightedSum += termWeight * y;
    };
    for (const link of linksOf[node]) {
      const startY = ys[link.source] + link.sourcePortY;
      const endY = ys[link.target] + link.targetPortY;
      if (node === link.source) {
        pull(LINK_WEIGHT, endY - link.sourcePortY);
        for (const dummy of link.dummies) {
          // the start of the line through the end of the link and the dummy node
          const t = progress(link, dummy);
          const lineStartY =
            (ys[dummy] + DUMMY_HEIGHT / 2 - t * endY) / (1 - t);
          pull(LINE_WEIGHT * (1 - t) ** 2, lineStartY - link.sourcePortY);
        }
      } else if (node === link.target) {
        pull(LINK_WEIGHT, startY - link.targetPortY);
        for (const dummy of link.dummies) {
          // the end of the line through the start of the link and the dummy node
          const t = progress(link, dummy);
          const lineEndY =
            (ys[dummy] + DUMMY_HEIGHT / 2 - (1 - t) * startY) / t;
          pull(LINE_WEIGHT * t ** 2, lineEndY - link.targetPortY);
        }
      } else {
        const t = progress(link, node);
        pull(LINE_WEIGHT, startY + t * (endY - startY) - DUMMY_HEIGHT / 2);
      }
    }
    return { y: weightedSum / weight, weight };
  };

  for (let round = 0; round < MAX_PLACEMENT_ROUNDS; round++) {
    let maxShift = 0;
    const layers = round % 2 === 0 ? order : [...order].reverse();
    for (const layer of layers) {
      const placed = placeInOrder(
        layer.map(node => graph.nodes[node].height),
        layer.map(target)
      );
      layer.forEach((node, index) => {
        maxShift = Math.max(maxShift, Math.abs(placed[index] - ys[node]));
        ys[node] = placed[index];
      });
    }
    if (maxShift < PLACEMENT_TOLERANCE) {
      break;
    }
  }

  // Rounding keeps the gaps: they and all heights are multiples of the grid.
  return ys.map(y => Math.round(y / GRID) * GRID);
}

/**
 * Places a layer as close as possible to the target positions of its nodes (weighted least
 * squares), keeping their order with a gap between them.
 */
function placeInOrder(
  heights: number[],
  targets: { y: number; weight: number }[]
): number[] {
  // Without the gaps, the constraint is just that the positions do not decrease.
  const offsets: number[] = [];
  let offset = 0;
  for (const height of heights) {
    offsets.push(offset);
    offset += height + NODE_GAP;
  }

  const blocks: { size: number; weight: number; weightedSum: number }[] = [];
  const mean = (block: { weight: number; weightedSum: number }) =>
    block.weightedSum / block.weight;
  targets.forEach((target, index) => {
    blocks.push({
      size: 1,
      weight: target.weight,
      weightedSum: target.weight * (target.y - offsets[index])
    });
    while (
      blocks.length > 1 &&
      mean(blocks[blocks.length - 2]) >= mean(blocks[blocks.length - 1])
    ) {
      const last = blocks.pop();
      const previous = blocks[blocks.length - 1];
      previous.size += last.size;
      previous.weight += last.weight;
      previous.weightedSum += last.weightedSum;
    }
  });

  return blocks
    .flatMap(block => Array.from({ length: block.size }, () => mean(block)))
    .map((y, index) => y + offsets[index]);
}

/**
 * x of each layer relative to the left of the drawing. The layers are as far apart as the widest
 * operator of each layer needs, with its workflow inputs, constants and workflow outputs.
 */
function layerPositions(
  graph: LayeredGraph,
  geometries: OperatorGeometry[]
): number[] {
  const extent = (layer: number, side: 'leftExtent' | 'rightExtent') =>
    Math.max(
      side === 'leftExtent'
        ? IO_LABEL_OVERHANG
        : OPERATOR_WIDTH + IO_LABEL_OVERHANG,
      ...graph.nodes
        .filter(node => node.layer === layer && node.operator !== null)
        .map(node => geometries[node.operator][side])
    );

  const xs = [extent(0, 'leftExtent')];
  for (let layer = 1; layer < graph.layerCount; layer++) {
    xs.push(
      xs[layer - 1] +
        extent(layer - 1, 'rightExtent') +
        LAYER_GAP +
        extent(layer, 'leftExtent')
    );
  }
  return xs;
}

/** The content with the new positions, workflow ios next to their operators and straight links */
function arrangedContent(
  content: WorkflowContent,
  geometries: OperatorGeometry[],
  positions: Map<string, Position>
): WorkflowContent {
  const operators = content.operators.map(operator => ({
    ...operator,
    position: positions.get(operator.id)
  }));
  const geometryById = new Map(
    content.operators.map((operator, index) => [operator.id, geometries[index]])
  );

  const placeIo = (io: IOConnector, isInput: boolean): IOConnector => {
    const position = positions.get(io.operator_id);
    const geometry = geometryById.get(io.operator_id);
    const row = (isInput ? geometry?.inputRows : geometry?.outputRows)?.get(
      io.connector_id
    );
    if (position === undefined || row === undefined) {
      return io;
    }
    return {
      ...io,
      position: {
        x:
          position.x +
          (isInput ? WORKFLOW_INPUT_OFFSET_X : WORKFLOW_OUTPUT_OFFSET_X),
        y: position.y + FIRST_IO_ROW_Y + row * IO_ROW_HEIGHT
      }
    };
  };
  const inputs = content.inputs.map(input => placeIo(input, true));
  const outputs = content.outputs.map(output => placeIo(output, false));

  // The link ends at workflow inputs and outputs repeat their positions.
  const ioPositions = new Map(
    [...inputs, ...outputs].map(io => [io.id, io.position])
  );
  const linkEnd = (vertex: Vertex): Vertex =>
    positions.has(vertex.operator) || !ioPositions.has(vertex.connector.id)
      ? vertex
      : {
          ...vertex,
          connector: {
            ...vertex.connector,
            position: ioPositions.get(vertex.connector.id)
          }
        };
  const links: Link[] = content.links.map(link => ({
    ...link,
    start: linkEnd(link.start),
    end: linkEnd(link.end),
    path: [] as Position[]
  }));

  return { ...content, operators, inputs, outputs, links };
}
