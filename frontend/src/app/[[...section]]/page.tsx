import { FlowOpsApp } from "@/components/flowops-app";

// One route for every section ("/", "/expenses", "/income", ...). Because they share this page,
// moving between sections keeps the app mounted and is handled entirely in the browser.
export function generateStaticParams() {
  return [{ section: [] }, ...["dashboard", "banks", "expenses", "income", "savings", "settings"].map((key) => ({ section: [key] }))];
}

export default function SectionPage() {
  return <FlowOpsApp />;
}
