import React from "react";
import { ArrowRight, Cpu, Database, LayoutDashboard, Server } from "lucide-react";

export default function ArchitectureDiagram({ s3Connected }) {
  return (
    <section className="panel" aria-label="System Architecture Visualization">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">System Architecture Flow</h2>
          <p className="panel-subtitle">
            On-demand serverless execution is simulated locally via a stateless Python query function reading directly from Floci S3.
          </p>
        </div>
        <span className="sim-badge" style={{ background: "#f0fdfa", color: "#0f766e", borderColor: "#99f6e4" }}>
          Local Serverless Simulation
        </span>
      </div>

      <div className="arch-flow">
        <div className="arch-node">
          <div className="arch-node-title">
            <LayoutDashboard size={17} color="#0284c7" />
            React + Vite UI
          </div>
          <span className="arch-node-tag">Port 5173</span>
          <p className="arch-node-desc">
            GenomeQuery dashboard sends filter parameters and renders paginated results, latency metrics, and validation states.
          </p>
        </div>

        <div className="arch-arrow">
          <ArrowRight size={18} />
          <span>HTTP JSON</span>
        </div>

        <div className="arch-node">
          <div className="arch-node-title">
            <Server size={17} color="#0f766e" />
            Flask API Gateway
          </div>
          <span className="arch-node-tag">Port 5001 (CORS)</span>
          <p className="arch-node-desc">
            Validates gene, chromosome, mutation, and expression inputs before invoking the query handler.
          </p>
        </div>

        <div className="arch-arrow">
          <ArrowRight size={18} />
          <span>Invoke</span>
        </div>

        <div className="arch-node highlight">
          <div className="arch-node-title">
            <Cpu size={17} color="#0f766e" />
            Query Function
          </div>
          <span className="arch-node-tag">Local Serverless Simulation</span>
          <p className="arch-node-desc">
            On-demand Python + Pandas function executes per request, applies filters, and measures runtime in ms.
          </p>
        </div>

        <div className="arch-arrow">
          <ArrowRight size={18} />
          <span>Path-Style S3</span>
        </div>

        <div className="arch-node">
          <div className="arch-node-title">
            <Database size={17} color={s3Connected ? "#059669" : "#dc2626"} />
            Floci Local S3
          </div>
          <span className="arch-node-tag">
            127.0.0.1:4566 ({s3Connected ? "Connected" : "Offline"})
          </span>
          <p className="arch-node-desc">
            Boto3 fetches <code>genomic_data.csv</code> from bucket <code>genomic-data</code> on each query.
          </p>
        </div>
      </div>
    </section>
  );
}
