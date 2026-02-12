import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Sidebar } from "./components/Sidebar";
import { SummaryCards } from "./components/SummaryCards";
import { MlSignalsTable } from "./components/MlSignalsTable";
import {
  SummaryResponse,
  MlSignal,
  fetchSummary,
  fetchMlSignals,
  createMlSignalsWebSocket
} from "./api";

function App() {
  const [selectedProduct, setSelectedProduct] = useState("BTC-USD");
  const [mlSignals, setMlSignals] = useState<MlSignal[]>([]);

  const {
    data: summary,
    isLoading: summaryLoading
  } = useQuery<SummaryResponse>({
    queryKey: ["summary", selectedProduct],
    queryFn: () => fetchSummary(selectedProduct),
    refetchInterval: 5000
  });

  useEffect(() => {
    let cancelled = false;
    fetchMlSignals()
      .then((signals) => {
        if (!cancelled) {
          setMlSignals(signals);
        }
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const ws = createMlSignalsWebSocket();
    ws.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data) as MlSignal[];
        setMlSignals(payload);
      } catch {
        return;
      }
    };
    ws.onerror = () => undefined;
    return () => {
      ws.close();
    };
  }, []);

  const filteredSignals = useMemo(
    () => mlSignals.filter((s) => s.product_id === selectedProduct),
    [mlSignals, selectedProduct]
  );

  return (
    <div className="layout">
      <Sidebar selectedProduct={selectedProduct} onSelectProduct={setSelectedProduct} />
      <main className="main">
        <header className="main-header">
          <h1 className="title">Crypto Market Dashboard</h1>
          <div className="subtitle">Live analytics and ML signals</div>
        </header>
        <section className="section">
          <SummaryCards summary={summary} isLoading={summaryLoading} />
        </section>
        <section className="section">
          <MlSignalsTable signals={filteredSignals} />
        </section>
      </main>
    </div>
  );
}

export default App;

