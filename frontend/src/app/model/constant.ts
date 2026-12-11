import { IOType, IOTypeOption } from 'hetida-flowchart';
import { Position } from './position';

export interface Constant {
  id: string;
  name?: string;
  data_type: IOType;
  // allowed values of ENUM inputs
  enum_values?: string[] | null;
  operator_id: string;
  connector_id: string;
  operator_name: string;
  connector_name: string;
  position?: Position;
  value: string;
  type: IOTypeOption;
}
