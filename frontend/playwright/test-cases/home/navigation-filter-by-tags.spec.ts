import { expect, test } from '../fixtures/fixture';

const versionTag = '0.1.0';

const namesAndTags = (browserName: string, retry: number) => {
  const suffix = `${browserName} ${retry}`;
  return {
    category: `Test tag filter ${suffix}`,
    component: `Test tag filter component ${suffix}`,
    workflow: `Test tag filter workflow ${suffix}`,
    reportTag: `Report-${browserName}-${retry}`,
    waterTag: `Wasser-${browserName}-${retry}`
  };
};

test('Filter components and workflows by tags in the navigation', async ({
  page,
  hetidaDesigner,
  backendApi,
  browserName
}, testInfo) => {
  // Arrange
  const { category, component, workflow, reportTag, waterTag } = namesAndTags(
    browserName,
    testInfo.retry
  );
  const componentId = await backendApi.createComponent({
    name: component,
    category,
    description: 'Has one tag',
    versionTag,
    tags: [reportTag],
    inputs: [],
    outputs: [],
    functionBody: 'return {}',
    documentation: ''
  });
  await backendApi.createWorkflow({
    name: workflow,
    category,
    versionTag,
    tags: [reportTag, waterTag],
    operatorTransformationIds: [componentId]
  });
  // The navigation is filled on page load.
  await hetidaDesigner.reloadPage();

  const categories = page.locator('hd-navigation-category');
  const items = page.locator('hd-navigation-item .text-ellipsis');

  // Act and assert
  // Components and workflows are shown together by default
  await expect(categories).not.toHaveCount(0);
  await hetidaDesigner.clickCategoryInNavigation(category);
  await expect(items).toHaveText([component, workflow]);
  await expect(categories).not.toHaveCount(1);

  // Any of the tags
  await hetidaDesigner.addTagFilterInNavigation(waterTag);
  await expect(categories).toHaveCount(1);
  await expect(items).toHaveText([workflow]);
  await hetidaDesigner.addTagFilterInNavigation(reportTag);
  await expect(items).toHaveText([component, workflow]);

  // All of the tags
  await page.getByRole('radio', { name: 'All tags' }).click();
  await expect(items).toHaveText([workflow]);

  // Together with the type
  await page.getByTestId('components-navigation-container').click();
  await expect(categories).toHaveCount(0);
  await hetidaDesigner.clickWorkflowsInNavigation();
  await hetidaDesigner.clickCategoryInNavigation(category);
  await expect(items).toHaveText([workflow]);

  // Removing a tag shows more again
  await page
    .getByTestId('tags-navigation-container')
    .getByRole('button', { name: `remove ${waterTag}` })
    .click();
  await hetidaDesigner.clickAllInNavigation();
  await expect(items).toHaveText([component, workflow]);
});

test.afterEach(async ({ backendApi, browserName }, testInfo) => {
  const { component, workflow } = namesAndTags(browserName, testInfo.retry);
  for (const name of [workflow, component]) {
    await backendApi.deleteTransformationsByName(name);
  }
});
