import { BrowserRouter, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import Documents from "./pages/Documents";
import IndexStatus from "./pages/IndexStatus";
import Query from "./pages/Query";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="documents" element={<Documents />} />
          <Route path="query" element={<Query />} />
          <Route path="index" element={<IndexStatus />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
