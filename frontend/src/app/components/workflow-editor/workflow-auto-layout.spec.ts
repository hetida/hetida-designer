import { IOType, IOTypeOption } from 'hetida-flowchart';
import { RevisionState } from 'src/app/enums/revision-state';
import { TransformationType } from 'src/app/enums/transformation-type';
import { Constant } from 'src/app/model/constant';
import { IOConnector } from 'src/app/model/io-connector';
import { Operator } from 'src/app/model/operator';
import { Position } from 'src/app/model/position';
import { WorkflowContent } from 'src/app/model/workflow-content';
import { Utils } from 'src/app/utils/utils';
import { autoLayoutWorkflowContent } from './workflow-auto-layout';

/** An operator output or input: operator id and index of the output or input */
type Port = [string, number];

const emptyContent = (): WorkflowContent => ({
  operators: [],
  links: [],
  inputs: [],
  outputs: [],
  constants: []
});

const connectorId = (operatorId: string, kind: 'in' | 'out', index: number) =>
  `${operatorId}-${kind}${index}`;

function addOperator(
  content: WorkflowContent,
  id: string,
  {
    inputs = 1,
    outputs = 1,
    position = { x: 0, y: 0 },
    // optional inputs which are not exposed, so the flowchart hides them
    hiddenInputs = [] as number[]
  } = {}
): void {
  content.operators.push({
    id,
    revision_group_id: `${id}-group`,
    name: id,
    type: TransformationType.COMPONENT,
    state: RevisionState.DRAFT,
    version_tag: '1.0.0',
    transformation_id: `${id}-transformation`,
    inputs: Array.from({ length: inputs }, (_, index) => ({
      id: connectorId(id, 'in', index),
      name: `in${index}`,
      data_type: IOType.ANY,
      type: hiddenInputs.includes(index)
        ? IOTypeOption.OPTIONAL
        : IOTypeOption.REQUIRED,
      exposed: !hiddenInputs.includes(index),
      position: { x: 0, y: 0 }
    })),
    outputs: Array.from({ length: outputs }, (_, index) => ({
      id: connectorId(id, 'out', index),
      name: `out${index}`,
      data_type: IOType.ANY,
      position: { x: 0, y: 0 }
    })),
    position
  });
}

function addLink(
  content: WorkflowContent,
  [source, output]: Port,
  [target, input]: Port
): void {
  content.links.push({
    id: `${source}.${output}->${target}.${input}`,
    start: {
      operator: source,
      connector: {
        id: connectorId(source, 'out', output),
        name: `out${output}`,
        data_type: IOType.ANY,
        position: { x: 0, y: 0 }
      }
    },
    end: {
      operator: target,
      connector: {
        id: connectorId(target, 'in', input),
        name: `in${input}`,
        data_type: IOType.ANY,
        position: { x: 0, y: 0 }
      }
    },
    path: [{ x: 123, y: 456 }]
  });
}

function workflowIo(
  [operatorId, index]: Port,
  kind: 'in' | 'out',
  name: string
): IOConnector {
  return {
    id: `workflow-${connectorId(operatorId, kind, index)}`,
    name,
    data_type: IOType.ANY,
    operator_id: operatorId,
    connector_id: connectorId(operatorId, kind, index),
    operator_name: operatorId,
    connector_name: `${kind}${index}`,
    position: { x: 3, y: 7 },
    type: IOTypeOption.REQUIRED
  };
}

function addWorkflowInput(
  content: WorkflowContent,
  target: Port,
  name = `input of ${target.join('.')}`
): void {
  const input = workflowIo(target, 'in', name);
  content.inputs.push(input);
  if (name !== '') {
    content.links.push({
      id: `link to ${input.id}`,
      start: {
        connector: { ...input, name, position: { ...input.position } }
      },
      end: {
        operator: target[0],
        connector: {
          id: input.connector_id,
          name: input.connector_name,
          data_type: IOType.ANY,
          position: { x: 0, y: 0 }
        }
      },
      path: [{ x: 1, y: 2 }]
    });
  }
}

function addWorkflowOutput(content: WorkflowContent, source: Port): void {
  const output = workflowIo(source, 'out', `output of ${source.join('.')}`);
  content.outputs.push(output);
  content.links.push({
    id: `link from ${output.id}`,
    start: {
      operator: source[0],
      connector: {
        id: output.connector_id,
        name: output.connector_name,
        data_type: IOType.ANY,
        position: { x: 0, y: 0 }
      }
    },
    end: {
      connector: { ...output, position: { ...output.position } }
    },
    path: []
  });
}

function addConstant(content: WorkflowContent, [target, input]: Port): void {
  content.constants.push({
    id: `constant-${connectorId(target, 'in', input)}`,
    data_type: IOType.ANY,
    operator_id: target,
    connector_id: connectorId(target, 'in', input),
    operator_name: target,
    connector_name: `in${input}`,
    value: '42',
    type: IOTypeOption.REQUIRED
  });
}

const positionOf = (content: WorkflowContent, operatorId: string): Position =>
  content.operators.find(operator => operator.id === operatorId).position;

/*
 * What the flowchart draws, see FlowchartComponentConverter: operators are 360 wide, and the
 * labels of their inputs and outputs stick out by 20 on either side. A constant widens the label
 * of its input to 110 left of the operator. Workflow inputs and outputs are 180 x 20.
 */
const isShown = (input: Operator['inputs'][number]) =>
  input.type !== IOTypeOption.OPTIONAL || input.exposed === true;

function operatorHeight(operator: Operator): number {
  const rows = Math.max(
    operator.inputs.filter(isShown).length,
    operator.outputs.length
  );
  const hasOptionalInputs = operator.inputs.some(
    input => input.type === IOTypeOption.OPTIONAL
  );
  return 50 + rows * 30 + 10 + (hasOptionalInputs ? 20 : 0);
}

interface Box {
  name: string;
  left: number;
  right: number;
  top: number;
  bottom: number;
}

function operatorBox(content: WorkflowContent, operatorId: string): Box {
  const operator = content.operators.find(op => op.id === operatorId);
  return {
    name: operatorId,
    left: operator.position.x - 20,
    right: operator.position.x + 380,
    top: operator.position.y,
    bottom: operator.position.y + operatorHeight(operator)
  };
}

/** The part of the label of a constant input that sticks out further than other labels */
function constantBox(content: WorkflowContent, constant: Constant): Box {
  const operator = content.operators.find(op => op.id === constant.operator_id);
  const row = operator.inputs
    .filter(isShown)
    .findIndex(input => input.id === constant.connector_id);
  return {
    name: constant.id,
    left: operator.position.x - 110,
    right: operator.position.x - 20,
    top: operator.position.y + 60 + row * 30,
    bottom: operator.position.y + 60 + row * 30 + 20
  };
}

function workflowIoBox(io: IOConnector): Box {
  return {
    name: io.name,
    left: io.position.x,
    right: io.position.x + 180,
    top: io.position.y,
    bottom: io.position.y + 20
  };
}

const shownWorkflowIos = (content: WorkflowContent) =>
  [...content.inputs, ...content.outputs].filter(io => io.name !== '');

function drawnBoxes(content: WorkflowContent): Box[] {
  return [
    ...content.operators.map(operator => operatorBox(content, operator.id)),
    ...content.constants.map(constant => constantBox(content, constant)),
    ...shownWorkflowIos(content).map(workflowIoBox)
  ];
}

function expectNoOverlaps(content: WorkflowContent): void {
  const boxes = drawnBoxes(content);
  boxes.forEach((a, index) => {
    for (const b of boxes.slice(index + 1)) {
      const overlap =
        a.left < b.right &&
        b.left < a.right &&
        a.top < b.bottom &&
        b.top < a.bottom;
      expect(overlap).withContext(`${a.name} overlaps ${b.name}`).toBeFalse();
    }
  });
}

/** Every link starts right of the end of what it comes from and ends left of where it goes. */
function expectLinksLeftToRight(content: WorkflowContent): void {
  const boxOfVertex = (operatorId: string, ioId: string) => {
    if (content.operators.some(operator => operator.id === operatorId)) {
      return operatorBox(content, operatorId);
    }
    return workflowIoBox(
      [...content.inputs, ...content.outputs].find(io => io.id === ioId)
    );
  };
  for (const link of content.links) {
    const source = boxOfVertex(link.start.operator, link.start.connector.id);
    const target = boxOfVertex(link.end.operator, link.end.connector.id);
    expect(source.right)
      .withContext(`${source.name} must be left of ${target.name}`)
      .toBeLessThan(target.left);
  }
}

/** Where the flowchart draws a link between two operators, as a straight line */
function linkLine(
  content: WorkflowContent,
  [source, output]: Port,
  [target, input]: Port
): { start: Position; end: Position } {
  const s = positionOf(content, source);
  const t = positionOf(content, target);
  const targetOperator = content.operators.find(op => op.id === target);
  const inputRow = targetOperator.inputs
    .filter(isShown)
    .findIndex(connector => connector.id === connectorId(target, 'in', input));
  return {
    start: { x: s.x + 370, y: s.y + 70 + output * 30 },
    end: { x: t.x - 10, y: t.y + 70 + inputRow * 30 }
  };
}

function lineCrossesBox(
  { start, end }: { start: Position; end: Position },
  box: Box
): boolean {
  // the part of the line within the x range of the box
  const t0 = Math.max(0, (box.left - start.x) / (end.x - start.x));
  const t1 = Math.min(1, (box.right - start.x) / (end.x - start.x));
  if (t0 > t1) {
    return false;
  }
  const y0 = start.y + t0 * (end.y - start.y);
  const y1 = start.y + t1 * (end.y - start.y);
  return Math.max(y0, y1) > box.top && Math.min(y0, y1) < box.bottom;
}

function expectOnGrid(content: WorkflowContent): void {
  const positions = [
    ...content.operators.map(operator => operator.position),
    ...content.inputs.map(input => input.position),
    ...content.outputs.map(output => output.position)
  ];
  for (const position of positions) {
    expect(position.x % 10)
      .withContext(`x ${position.x}`)
      .toBe(0);
    expect(position.y % 10)
      .withContext(`y ${position.y}`)
      .toBe(0);
  }
}

/** Deterministic pseudo random numbers in [0, 1) (Park-Miller) */
function randomNumbers(seed: number): () => number {
  let state = seed;
  return () => {
    state = (state * 16807) % 2147483647;
    return (state - 1) / 2147483646;
  };
}

/**
 * A random workflow scattered over the canvas. Links only go from an operator to one created
 * later, so it is acyclic, but the operators are listed in random order.
 */
function randomWorkflow(seed: number): WorkflowContent {
  const random = randomNumbers(seed);
  const pick = (count: number) => Math.floor(random() * count);
  const content = emptyContent();
  const operatorCount = 2 + pick(14);
  const ids = Array.from({ length: operatorCount }, (_, index) => `op${index}`);
  for (const id of ids) {
    addOperator(content, id, {
      inputs: 1 + pick(4),
      outputs: 1 + pick(3),
      position: { x: pick(4000) - 2000, y: pick(3000) - 1500 }
    });
  }
  const operatorById = new Map(content.operators.map(op => [op.id, op]));
  const linkedOutputs = new Set<string>();

  ids.forEach((id, index) => {
    operatorById.get(id).inputs.forEach((_, input) => {
      if (index > 0 && random() < 0.6) {
        const source = ids[pick(index)];
        const output = pick(operatorById.get(source).outputs.length);
        addLink(content, [source, output], [id, input]);
        linkedOutputs.add(connectorId(source, 'out', output));
      } else if (random() < 0.5) {
        addConstant(content, [id, input]);
      } else {
        addWorkflowInput(content, [id, input]);
      }
    });
  });
  for (const id of ids) {
    operatorById.get(id).outputs.forEach((_, output) => {
      // an output linked to a workflow output is not linked to anything else
      if (
        !linkedOutputs.has(connectorId(id, 'out', output)) &&
        random() < 0.7
      ) {
        addWorkflowOutput(content, [id, output]);
      }
    });
  }

  for (let index = content.operators.length - 1; index > 0; index--) {
    const other = pick(index + 1);
    [content.operators[index], content.operators[other]] = [
      content.operators[other],
      content.operators[index]
    ];
  }
  return content;
}

describe('autoLayoutWorkflowContent', () => {
  it('places a chain of operators from left to right with straight links', () => {
    // Arrange
    const content = emptyContent();
    addOperator(content, 'A', { position: { x: 1200, y: 400 } });
    addOperator(content, 'B', { position: { x: 0, y: 0 } });
    addOperator(content, 'C', { position: { x: 600, y: 800 } });
    addLink(content, ['A', 0], ['B', 0]);
    addLink(content, ['B', 0], ['C', 0]);

    // Act
    const laidOut = autoLayoutWorkflowContent(content);

    // Assert
    const [a, b, c] = ['A', 'B', 'C'].map(id => positionOf(laidOut, id));
    // 360 operator, 20 output labels, 100 gap, 20 input labels
    expect(b.x - a.x).toBe(500);
    expect(c.x - b.x).toBe(500);
    expect(b.y).toBe(a.y);
    expect(c.y).toBe(a.y);
  });

  it('starts at the top left corner of the current drawing', () => {
    // Arrange
    const content = emptyContent();
    addOperator(content, 'A', { position: { x: 1235, y: 447 } });
    addOperator(content, 'B', { position: { x: 335, y: 951 } });
    addLink(content, ['A', 0], ['B', 0]);

    // Act
    const laidOut = autoLayoutWorkflowContent(content);

    // Assert
    // the labels of the inputs of B stick out to x 315
    expect(positionOf(laidOut, 'A')).toEqual({ x: 330, y: 440 });
  });

  it('puts an operator without incoming links next to the first operator it feeds', () => {
    // Arrange
    const content = emptyContent();
    for (const id of ['A', 'B', 'C', 'D', 'X']) {
      addOperator(content, id, { inputs: 2 });
    }
    addLink(content, ['A', 0], ['B', 0]);
    addLink(content, ['B', 0], ['C', 0]);
    addLink(content, ['C', 0], ['D', 0]);
    addLink(content, ['X', 0], ['D', 1]);

    // Act
    const laidOut = autoLayoutWorkflowContent(content);

    // Assert
    expect(positionOf(laidOut, 'X').x).toBe(positionOf(laidOut, 'C').x);
    expectNoOverlaps(laidOut);
  });

  it('keeps a link spanning several layers clear of the operators it passes', () => {
    // Arrange
    const content = emptyContent();
    addOperator(content, 'A', { outputs: 2 });
    // so high that the link from the second output of A to D would cross them if it ran
    // straight from left to right
    addOperator(content, 'B', { inputs: 4 });
    addOperator(content, 'C', { inputs: 4 });
    addOperator(content, 'D', { inputs: 2 });
    addLink(content, ['A', 0], ['B', 0]);
    addLink(content, ['B', 0], ['C', 0]);
    addLink(content, ['C', 0], ['D', 0]);
    addLink(content, ['A', 1], ['D', 1]);

    // Act
    const laidOut = autoLayoutWorkflowContent(content);

    // Assert
    const longLink = linkLine(laidOut, ['A', 1], ['D', 1]);
    for (const passed of ['B', 'C']) {
      expect(lineCrossesBox(longLink, operatorBox(laidOut, passed)))
        .withContext(`link crosses ${passed}`)
        .toBeFalse();
    }
  });

  it('orders the operators of a layer such that links do not cross', () => {
    // Arrange
    const content = emptyContent();
    addOperator(content, 'S', { position: { x: 0, y: 0 } });
    addOperator(content, 'A', { position: { x: 600, y: 0 } });
    addOperator(content, 'B', { position: { x: 600, y: 300 } });
    addOperator(content, 'C', { position: { x: 1200, y: 0 } });
    addOperator(content, 'D', { position: { x: 1200, y: 300 } });
    addLink(content, ['S', 0], ['A', 0]);
    addLink(content, ['S', 0], ['B', 0]);
    addLink(content, ['A', 0], ['D', 0]);
    addLink(content, ['B', 0], ['C', 0]);

    // Act
    const laidOut = autoLayoutWorkflowContent(content);

    // Assert
    const [a, b, c, d] = ['A', 'B', 'C', 'D'].map(id =>
      positionOf(laidOut, id)
    );
    expect(Math.sign(a.y - b.y)).toBe(Math.sign(d.y - c.y));
  });

  it('takes the inputs and outputs of the operators into account for the order', () => {
    // Arrange: A feeds the lower input of C, B the upper one
    const content = emptyContent();
    addOperator(content, 'A', { position: { x: 0, y: 0 } });
    addOperator(content, 'B', { position: { x: 0, y: 300 } });
    addOperator(content, 'C', { inputs: 2, position: { x: 600, y: 0 } });
    addLink(content, ['A', 0], ['C', 1]);
    addLink(content, ['B', 0], ['C', 0]);

    // Act
    const laidOut = autoLayoutWorkflowContent(content);

    // Assert
    expect(positionOf(laidOut, 'B').y).toBeLessThan(positionOf(laidOut, 'A').y);
  });

  it('makes room for operators with many inputs and outputs', () => {
    // Arrange
    const content = emptyContent();
    addOperator(content, 'P', { outputs: 2 });
    addOperator(content, 'Q', { inputs: 5, position: { x: 0, y: 0 } });
    addOperator(content, 'R', { position: { x: 0, y: 10 } });
    addLink(content, ['P', 0], ['Q', 0]);
    addLink(content, ['P', 1], ['R', 0]);

    // Act
    const laidOut = autoLayoutWorkflowContent(content);

    // Assert
    const q = positionOf(laidOut, 'Q');
    const r = positionOf(laidOut, 'R');
    expect(q.x).toBe(r.x);
    // Q is 50 + 5 * 30 + 10 high, followed by a gap of 40
    expect(r.y - q.y).toBeGreaterThanOrEqual(250);
  });

  it('places workflow inputs and outputs in the rows of their operator inputs and outputs', () => {
    // Arrange
    const content = emptyContent();
    addOperator(content, 'A', {
      inputs: 3,
      outputs: 2,
      hiddenInputs: [1],
      position: { x: 1000, y: 1000 }
    });
    addWorkflowInput(content, ['A', 0]);
    addWorkflowInput(content, ['A', 2]);
    addWorkflowOutput(content, ['A', 1]);
    // not drawn, since the input is hidden
    addWorkflowInput(content, ['A', 1], '');

    // Act
    const laidOut = autoLayoutWorkflowContent(content);

    // Assert
    const a = positionOf(laidOut, 'A');
    expect(laidOut.inputs.map(input => input.position)).toEqual([
      { x: a.x - 250, y: a.y + 60 },
      // the second shown row, the hidden input has none
      { x: a.x - 250, y: a.y + 90 },
      // unchanged
      { x: 3, y: 7 }
    ]);
    expect(laidOut.outputs[0].position).toEqual({ x: a.x + 450, y: a.y + 90 });
  });

  it('moves the link ends at workflow inputs and outputs along and removes all bend points', () => {
    // Arrange
    const content = emptyContent();
    addOperator(content, 'A');
    addOperator(content, 'B');
    addLink(content, ['A', 0], ['B', 0]);
    addWorkflowInput(content, ['A', 0]);
    addWorkflowOutput(content, ['B', 0]);

    // Act
    const laidOut = autoLayoutWorkflowContent(content);

    // Assert
    expect(laidOut.links.map(link => link.path)).toEqual([[], [], []]);
    const [, inputLink, outputLink] = laidOut.links;
    expect(inputLink.start.connector.position).toEqual(
      laidOut.inputs[0].position
    );
    expect(outputLink.end.connector.position).toEqual(
      laidOut.outputs[0].position
    );
  });

  it('keeps operators with constants clear of the operators left of them', () => {
    // Arrange
    const content = emptyContent();
    addOperator(content, 'A');
    addOperator(content, 'B', { inputs: 2 });
    addLink(content, ['A', 0], ['B', 0]);
    addConstant(content, ['B', 1]);

    // Act
    const laidOut = autoLayoutWorkflowContent(content);

    // Assert
    expect(positionOf(laidOut, 'B').x - positionOf(laidOut, 'A').x).toBe(
      380 + 100 + 110
    );
  });

  it('stacks parts of the workflow which are not linked to each other', () => {
    // Arrange
    const content = emptyContent();
    addOperator(content, 'A', { position: { x: 0, y: 500 } });
    addOperator(content, 'B', { position: { x: 500, y: 500 } });
    addOperator(content, 'C', { inputs: 3, position: { x: 0, y: 0 } });
    addOperator(content, 'D', { position: { x: 500, y: 0 } });
    addLink(content, ['A', 0], ['B', 0]);
    addLink(content, ['C', 0], ['D', 0]);

    // Act
    const laidOut = autoLayoutWorkflowContent(content);

    // Assert: the upper part stays above
    const a = positionOf(laidOut, 'A');
    const c = positionOf(laidOut, 'C');
    expect(a.x).toBe(c.x);
    expect(a.y).toBeGreaterThan(c.y);
    expectNoOverlaps(laidOut);
  });

  it('lays out random workflows without overlaps, from left to right and on the grid', () => {
    for (let seed = 1; seed <= 40; seed++) {
      // Arrange
      const content = randomWorkflow(seed);

      // Act
      const laidOut = autoLayoutWorkflowContent(content);

      // Assert
      expectNoOverlaps(laidOut);
      expectLinksLeftToRight(laidOut);
      expectOnGrid(laidOut);
    }
  });

  it('leaves a workflow as it is when laying it out again', () => {
    for (let seed = 1; seed <= 40; seed++) {
      // Arrange
      const laidOut = autoLayoutWorkflowContent(randomWorkflow(seed));

      // Act
      const laidOutAgain = autoLayoutWorkflowContent(laidOut);

      // Assert
      expect(laidOutAgain).withContext(`seed ${seed}`).toEqual(laidOut);
    }
  });

  it('does not change the given content', () => {
    // Arrange
    const content = randomWorkflow(7);
    const original = Utils.deepCopy(content);

    // Act
    autoLayoutWorkflowContent(content);

    // Assert
    expect(content).toEqual(original);
  });

  it('lays out a workflow with a cycle, although the backend refuses those', () => {
    // Arrange
    const content = emptyContent();
    addOperator(content, 'A');
    addOperator(content, 'B');
    addLink(content, ['A', 0], ['B', 0]);
    addLink(content, ['B', 0], ['A', 0]);

    // Act
    const laidOut = autoLayoutWorkflowContent(content);

    // Assert
    expectNoOverlaps(laidOut);
  });

  it('lays out an empty workflow', () => {
    expect(autoLayoutWorkflowContent(emptyContent())).toEqual(emptyContent());
  });
});
