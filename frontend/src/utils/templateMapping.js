const TEMPLATE_DEFINITIONS = {
  lesson_plan: {
    templateId: "lesson_handout",
    label: "Lesson Plan Handout",
    sectionStyle: "handout",
    recommendedTab: "outline",
    description: "Structured teaching guide with objectives and key talking points.",
  },
  lecture_notes: {
    templateId: "lecture_outline",
    label: "Lecture Notes",
    sectionStyle: "outline",
    recommendedTab: "outline",
    description: "Hierarchical summary of lecture concepts and examples.",
  },
  lab_report: {
    templateId: "lab_protocol",
    label: "Lab Report Protocol",
    sectionStyle: "numbered",
    recommendedTab: "flowchart",
    description: "Sequential procedure, observations, and experimental takeaways.",
  },
  study_guide: {
    templateId: "study_cards",
    label: "Study Guide",
    sectionStyle: "cards",
    recommendedTab: "flashcards",
    description: "Exam-focused breakdown paired with active recall flashcards.",
  },
  summary: {
    templateId: "executive_summary",
    label: "Executive Summary",
    sectionStyle: "outline",
    recommendedTab: "outline",
    description: "Condensed overview of core ideas and conclusions.",
  },
  other: {
    templateId: "general_notes",
    label: "General Notes",
    sectionStyle: "outline",
    recommendedTab: "outline",
    description: "Flexible structured notes layout.",
  },
};

export function getTemplateForNote(category, recommendedTemplate) {
  const normalized = String(category || "other").toLowerCase().trim();
  const base = TEMPLATE_DEFINITIONS[normalized] || TEMPLATE_DEFINITIONS.other;
  return {
    ...base,
    category: normalized,
    templateId: recommendedTemplate || base.templateId,
  };
}
