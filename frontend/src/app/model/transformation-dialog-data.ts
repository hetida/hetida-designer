import { Transformation } from './transformation';

export interface TransformationDialogData {
  title: string;
  content: string;
  actionOk: string;
  actionCancel: string;
  deleteButtonText?: string;
  showDeleteButton?: boolean;
  showContainingWorkflows?: boolean;
  transformation?: Transformation;
  disabledState: {
    name: boolean;
    category: boolean;
    tag: boolean;
    tags: boolean;
    description: boolean;
  };
}
