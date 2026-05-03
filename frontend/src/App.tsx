import { useEffect, useState } from "react";
import { Layout } from "./components/Layout";
import { DailySummaryPage } from "./pages/DailySummaryPage";
import { EvaluationPage } from "./pages/EvaluationPage";
import { HotlistPage } from "./pages/HotlistPage";
import { NotesPage } from "./pages/NotesPage";
import { PipelinePage } from "./pages/PipelinePage";
import { RiskTopicsPage } from "./pages/RiskTopicsPage";
import { TopicDetailPage } from "./pages/TopicDetailPage";

function getRoute() {
  return window.location.hash.replace(/^#/, "") || "/";
}

export default function App() {
  const [route, setRoute] = useState(getRoute());

  useEffect(() => {
    const onHashChange = () => setRoute(getRoute());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  let page = <HotlistPage />;
  if (route.startsWith("/topics/")) {
    page = <TopicDetailPage topicId={decodeURIComponent(route.replace("/topics/", ""))} />;
  } else if (route === "/notes") {
    page = <NotesPage />;
  } else if (route === "/risks") {
    page = <RiskTopicsPage />;
  } else if (route === "/evaluation") {
    page = <EvaluationPage />;
  } else if (route === "/pipeline") {
    page = <PipelinePage />;
  } else if (route === "/daily") {
    page = <DailySummaryPage />;
  }

  return <Layout>{page}</Layout>;
}
