import { FC } from "react";

type SidebarProps = {
  selectedProduct: string;
  onSelectProduct: (productId: string) => void;
};

const products = ["BTC-USD", "ETH-USD"];

export const Sidebar: FC<SidebarProps> = ({ selectedProduct, onSelectProduct }) => {
  return (
    <aside className="sidebar">
      <div className="sidebar-section">
        <h2 className="sidebar-title">Tickers</h2>
        <ul className="sidebar-list">
          {products.map((p) => (
            <li key={p}>
              <button
                className={
                  p === selectedProduct ? "sidebar-item sidebar-item-active" : "sidebar-item"
                }
                onClick={() => onSelectProduct(p)}
              >
                {p}
              </button>
            </li>
          ))}
        </ul>
      </div>
      <div className="sidebar-section">
        <h2 className="sidebar-title">Sections</h2>
        <ul className="sidebar-list">
          <li className="sidebar-text">Market Overview</li>
          <li className="sidebar-text">Analytics</li>
          <li className="sidebar-text">ML Insights</li>
        </ul>
      </div>
    </aside>
  );
};

