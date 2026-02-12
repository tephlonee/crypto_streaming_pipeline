import { FC } from "react";
import { SummaryResponse } from "../api";

type SummaryCardsProps = {
  summary?: SummaryResponse;
  isLoading: boolean;
};

function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return "N/A";
  }
  if (Math.abs(value) >= 1) {
    return value.toFixed(2);
  }
  return value.toFixed(6);
}

export const SummaryCards: FC<SummaryCardsProps> = ({ summary, isLoading }) => {
  return (
    <div className="summary-grid">
      <div className="card">
        <div className="card-label">Current Price</div>
        <div className="card-value">
          {isLoading ? "Loading" : formatNumber(summary?.current_price)}
        </div>
      </div>
      <div className="card">
        <div className="card-label">24h Volume</div>
        <div className="card-value">
          {isLoading ? "Loading" : formatNumber(summary?.volume_24h)}
        </div>
      </div>
      <div className="card">
        <div className="card-label">Spread</div>
        <div className="card-value">
          {isLoading ? "Loading" : formatNumber(summary?.spread)}
        </div>
      </div>
      <div className="card">
        <div className="card-label">Volatility</div>
        <div className="card-value">
          {isLoading ? "Loading" : formatNumber(summary?.volatility)}
        </div>
      </div>
    </div>
  );
};

