import { InvestigationClient } from "@/components/investigation/InvestigationClient";
export default async function InvestigatePage({ params }: { params: Promise<{ roundId: string }> }) {
  const { roundId } = await params;
  return <InvestigationClient roundId={roundId}/>;
}
