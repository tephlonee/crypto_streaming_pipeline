import { FC } from "react";
import { MlSignal } from "../api";

type MlSignalsTableProps = {
  signals: MlSignal[];
};

function formatTime(value: string): string {
  if (!value) {
    return "";
  }
  return new Date(value).toLocaleTimeString();
}

export const MlSignalsTable: FC<MlSignalsTableProps> = ({ signals }) => {
  return (
    <div className="card">
      <div className="card-header">ML Signals</div>
      <table className="table">
        <thead>
          <tr>
            <th>Product</th>
            <th>Time</th>
            <th>Prediction</th>
          </tr>
        </thead>
        <tbody>
          {signals.map((s) => (
            <tr key={`${s.product_id}-${s.time}`}>
              <td>{s.product_id}</td>
              <td>{formatTime(s.time)}</td>
              <td>{s.prediction.toFixed(6)}</td>
            </tr>
          ))}
          {signals.length === 0 && (
            <tr>
              <td colSpan={3} className="table-empty">
                No signals
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
};

