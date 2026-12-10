import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import "reactflow/dist/style.css";
import "./index.css";
import Layout from "./Layout";
import Landing from "./pages/Landing";
import Dashboard from "./pages/Dashboard";
import Cases from "./pages/Cases";
import NewDispute from "./pages/NewDispute";
import Workspace from "./pages/Workspace";
import WhatIf from "./pages/WhatIf";
import Audit from "./pages/Audit";
import Report from "./pages/Report";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route element={<Layout />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/cases" element={<Cases />} />
          <Route path="/new" element={<NewDispute />} />
          <Route path="/cases/:id/edit" element={<NewDispute />} />
          <Route path="/cases/:id" element={<Workspace />} />
          <Route path="/cases/:id/whatif" element={<WhatIf />} />
          <Route path="/cases/:id/audit" element={<Audit />} />
          <Route path="/cases/:id/report" element={<Report />} />
          <Route path="*" element={<div className="py-20 text-center text-slate-500">Page not found.</div>} />
        </Route>
      </Routes>
    </BrowserRouter>
  </React.StrictMode>
);
