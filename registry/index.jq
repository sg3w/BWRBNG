# Erzeugt registry/applications.csv aus allen applications/*/meta.json.
# Aufruf (siehe STORAGE.md):
#   jq -rs -f registry/index.jq applications/*/meta.json > registry/applications.csv.tmp \
#     && mv registry/applications.csv.tmp registry/applications.csv

def cols: [
  "uid", "created", "updated", "state", "type",
  "company", "website", "intermediary", "position", "reference",
  "language", "channel", "deadline", "source", "input_sha256",
  "recommendation", "score_must_percent", "research_status", "red_flags_high", "review_rounds", "review_approved",
  "pdf", "submitted_at", "outcome_note", "path"
];

def row: [
  .uid, .created, .updated, .state, .application_type,
  .company.name, .company.website, .company.intermediary, .position.title, .position.reference_number,
  .language, .channel.method, .channel.deadline, .input.source, .input.sha256,
  .result.recommendation, .result.score_must_percent, .result.research_status, .result.red_flags_high,
  (.process.review_rounds | length), .result.review_approved,
  .result.pdf, .submission.submitted_at, .outcome.note,
  ("applications/" + .uid)
];

(cols | @csv),
(sort_by(.created)[] | row | @csv)
