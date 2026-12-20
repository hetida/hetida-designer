import { Injectable } from '@angular/core';
import { Subject } from 'rxjs';

/**
 * Passes commands, e.g. from the toolbar, to the workflow editor of a workflow, as
 * NgHetidaFlowchartService does for its flowchart.
 */
@Injectable({ providedIn: 'root' })
export class WorkflowEditorService {
  /** Ids of the workflows to lay out */
  public readonly autoLayout$ = new Subject<string>();

  public autoLayout(workflowId: string): void {
    this.autoLayout$.next(workflowId);
  }
}
