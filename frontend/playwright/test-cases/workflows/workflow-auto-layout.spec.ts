import { Page } from '@playwright/test';
import { expect, test } from '../fixtures/fixture';

const category = 'Test';
const versionTag = '0.1.0';

const names = (browserName: string, retry: number) => {
  const suffix = `${browserName} ${retry}`;
  return {
    component: `Test auto layout component ${suffix}`,
    workflow: `Test auto layout workflow ${suffix}`
  };
};

interface SavedWorkflowContent {
  operators: { id: string; position: { x: number; y: number } }[];
  inputs: { id: string; name: string }[];
  outputs: { id: string; name: string }[];
  links: {
    start: { operator?: string | null; connector: { id: string } };
    end: { operator?: string | null; connector: { id: string } };
  }[];
}

interface Box {
  left: number;
  right: number;
  top: number;
  bottom: number;
}

/**
 * The boxes drawn for the given elements of the flowchart by their names, in the coordinates of
 * the drawing, or null if they are not all drawn yet. An element is the group of everything
 * drawn for an operator, including the labels of its inputs and outputs, or for a workflow input
 * or output.
 */
async function drawnBoxes(
  page: Page,
  elementIds: Record<string, string>
): Promise<Record<string, Box> | null> {
  return page.evaluate(ids => {
    const svg = document.querySelector<SVGSVGElement>(
      'hd-workflow-editor svg.hetida-flowchart-svg'
    );
    const boxes: Record<string, Box> = {};
    for (const [name, id] of Object.entries(ids)) {
      let element = svg?.getElementById(id) as SVGGraphicsElement | null;
      if (!element) {
        return null;
      }
      while (element.parentNode !== svg) {
        element = element.parentNode as SVGGraphicsElement;
      }
      const box = element.getBBox();
      boxes[name] = {
        left: box.x,
        right: box.x + box.width,
        top: box.y,
        bottom: box.y + box.height
      };
    }
    return boxes;
  }, elementIds);
}

/** What is wrong with the drawing: overlapping elements and links not going from left to right */
function layoutProblems(
  boxes: Record<string, Box>,
  links: [string, string][]
): string[] {
  const problems: string[] = [];
  const entries = Object.entries(boxes);
  entries.forEach(([name, a], index) => {
    for (const [otherName, b] of entries.slice(index + 1)) {
      if (
        a.left < b.right &&
        b.left < a.right &&
        a.top < b.bottom &&
        b.top < a.bottom
      ) {
        problems.push(`${name} overlaps ${otherName}`);
      }
    }
  });
  for (const [source, target] of links) {
    if (boxes[source].right >= boxes[target].left) {
      problems.push(`${source} is not left of ${target}`);
    }
  }
  return problems;
}

// Auto layout arranges the workflow from left to right along its links, without operators,
// workflow inputs and outputs overlapping, and saves it.
test('Auto layout a messy workflow', async ({
  page,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const { component, workflow } = names(browserName, testInfo.retry);
  const componentId = await backendApi.createComponent({
    name: component,
    category,
    description: 'Passes its first input on',
    versionTag,
    inputs: [
      { name: 'x', dataType: 'ANY' },
      { name: 'y', dataType: 'ANY' }
    ],
    outputs: [{ name: 'z', dataType: 'ANY' }],
    functionBody: 'return {"z": x}',
    documentation: ''
  });
  // A chain A -> B -> C -> D, a link from A past B to C, and E, which only feeds D. The
  // operators are scattered from right to left and on top of each other, the workflow inputs
  // are right of the operators and the workflow output is left of them.
  const operator = (key: string, x: number, y: number) => ({
    key,
    transformationId: componentId,
    position: { x, y }
  });
  const { id: workflowId, operatorIds } = await backendApi.createLinkedWorkflow(
    {
      name: workflow,
      category,
      versionTag,
      operators: [
        operator('A', 1500, 0),
        operator('B', 1550, 40),
        operator('C', 700, 300),
        operator('D', 0, 100),
        operator('E', 720, 330)
      ],
      links: [
        ['A.z', 'B.x'],
        ['B.z', 'C.x'],
        ['A.z', 'C.y'],
        ['C.z', 'D.x'],
        ['E.z', 'D.y']
      ],
      inputs: ['A.x', 'A.y', 'B.y', 'E.x', 'E.y'].map((input, index) => ({
        input,
        position: { x: 2200, y: 40 * index }
      })),
      outputs: [{ output: 'D.z', position: { x: 200, y: 600 } }]
    }
  );

  const savedContent = async () =>
    (await backendApi.getTransformation(workflowId))
      .content as unknown as SavedWorkflowContent;
  const content = await savedContent();
  // The elements by name, an operator by its key, a workflow input or output by its name,
  // which is the operator input or output it is linked to, e.g. A_x.
  const elementIds: Record<string, string> = { ...operatorIds };
  const nameOfId = new Map(
    Object.entries(operatorIds).map(([key, id]) => [id, key])
  );
  for (const io of [...content.inputs, ...content.outputs]) {
    if (io.name) {
      elementIds[io.name] = `${workflowId}_${io.id}`;
      nameOfId.set(io.id, io.name);
    }
  }
  const links: [string, string][] = content.links.map(link => [
    nameOfId.get(link.start.operator ?? link.start.connector.id),
    nameOfId.get(link.end.operator ?? link.end.connector.id)
  ]);
  expect(links).toHaveLength(5 + 5 + 1);

  // The navigation is filled on page load.
  await hetidaDesigner.reloadPage();
  await hetidaDesigner.clickWorkflowsInNavigation();
  await hetidaDesigner.clickCategoryInNavigation(category);
  await hetidaDesigner.doubleClickItemInNavigation(
    `${workflow}(${versionTag})`
  );

  // The checks below do find the mess.
  await expect
    .poll(async () => (await drawnBoxes(page, elementIds)) !== null)
    .toBe(true);
  expect(layoutProblems(await drawnBoxes(page, elementIds), links)).not.toEqual(
    []
  );

  // Act
  await hetidaDesigner.clickIconInToolbar('Auto_layout');

  // Assert
  await expect
    .poll(
      async () => {
        const boxes = await drawnBoxes(page, elementIds);
        return boxes === null ? ['not drawn'] : layoutProblems(boxes, links);
      },
      { timeout: 15000 }
    )
    .toEqual([]);

  // The layout is saved: the operators are in the order of the links from left to right.
  await expect
    .poll(
      async () => {
        const x = new Map(
          (await savedContent()).operators.map(op => [
            nameOfId.get(op.id),
            op.position.x
          ])
        );
        return [
          x.get('A') < x.get('B'),
          x.get('B') < x.get('C'),
          x.get('C') < x.get('D'),
          x.get('E') < x.get('D')
        ];
      },
      { timeout: 15000 }
    )
    .toEqual([true, true, true, true]);
});

// A transformation can only be deleted once no workflow contains it anymore.
test.afterEach(async ({ backendApi, browserName }, testInfo) => {
  const { component, workflow } = names(browserName, testInfo.retry);
  for (const name of [workflow, component]) {
    await backendApi.deleteTransformationsByName(name);
  }
});
