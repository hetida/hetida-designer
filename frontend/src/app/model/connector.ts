import { IOType, IOTypeOption } from 'hetida-flowchart';
import { Position } from './position';

export interface Connector {
  id: string;
  name: string;
  data_type: IOType;
  // allowed values of ENUM inputs
  enum_values?: string[] | null;
  position: Position;
  exposed?: boolean;
  type?: IOTypeOption;
  value?: string;
}
