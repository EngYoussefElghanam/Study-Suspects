import type { LectureProcessing } from "@/types/contracts";

/** Presentation only: preserve the raw diagnostic codes for support, not students. */
export function lectureSteps(progress: LectureProcessing) {
  const fast = progress.single_call === true;
  const review = fast && progress.quality_review === true;
  const complete = progress.phase === "complete";
  const visual = progress.phase === "vision";
  const readingDetail = progress.ocr_fallback
    ? "Taking a second look at pages that are harder to read."
    : progress.remote_state === "retrying"
      ? "Trying another way to read your lecture."
      : progress.cache_hit || !visual
        ? "Your lecture material is saved."
        : progress.visual_total > 0 && progress.visual_done > 0
          ? `${Math.min(progress.visual_done, progress.visual_total)} of ${progress.visual_total} pages checked.`
          : "Finding the text, examples and clues in your slides.";
  const steps = fast ? [
    { title: "Looking into your lecture", detail: readingDetail },
    { title: "Finding the key ideas", detail: complete
      ? `${progress.topics_done} study topics are ready.`
      : "Grouping related ideas into topics you can study." },
    ...(review ? [{
      title: "Double-checking your topics",
      detail: progress.review_result === "partial"
        ? "Some topics still need your review."
        : progress.review_result === "reviewed"
          ? "Related ideas are checked and your sources are saved."
          : progress.review_result === "fallback" || progress.review_result === "skipped"
            ? "Your notes are saved. Please check the topics before investigating."
            : "Checking topic names, removing duplicates and keeping the evidence.",
    }] : []),
  ] : [
    { title: "Looking into your lecture", detail: readingDetail },
    { title: "Finding the key ideas", detail: "Discovering the important concepts in your material." },
    { title: "Connecting the clues", detail: "Bringing definitions, worked examples and related ideas together." },
    { title: "Preparing your case notebook", detail: `${progress.topics_done} of ${progress.topics_total} topics ready.` },
  ];
  const stage = complete ? steps.length : fast
    ? visual ? 0 : review && ["review", "write"].includes(progress.phase) ? 2 : 1
    : Math.max(0, ["vision", "map", "organize", "write"].indexOf(progress.phase));
  const needsReview = !!progress.local_grouping || !!progress.map_issue || !!progress.review_issue ||
    ["fallback", "skipped", "partial"].includes(progress.review_result ?? "");
  return {steps, stage, review, complete, needsReview};
}

export function friendlyLectureNotice(message: string): string {
  // Older saved reports may contain diagnostic wording; keep the educational
  // warning and page references without exposing implementation details.
  const page = message.match(/PaddleOCR returned no text on page (\d+)/i);
  if (page) return `Page ${page[1]} could not be read reliably. Check it in the original PDF.`;
  if (/PaddleOCR|OCR\.space|PADDLEOCR_ACCESS_TOKEN|GROQ_API|backend\/\.env/i.test(message)) {
    return "Some pages needed another reading method. Check equations, diagrams and tables against the original PDF.";
  }
  if (/OCR unavailable|OCR unsuccessful/i.test(message)) {
    return message.replace(/OCR unavailable or unsuccessful/i, "Some text could not be read reliably; check the original PDF");
  }
  if (/AI concept generation failed|invalid source references/i.test(message)) {
    return "Your lecture is saved. Some topics still need to be checked or prepared.";
  }
  if (/local source headings|locally validated topics/i.test(message)) {
    return "Some topics were prepared directly from your lecture. Review them before investigating.";
  }
  return message;
}
