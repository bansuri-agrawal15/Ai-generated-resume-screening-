export default function ScoreBreakdown({
  overallScore,
  breakdown,
  detailedBreakdown,
  unknownComponents = [],
}) {
  const components = detailedBreakdown?.components || {};
  const weights = detailedBreakdown?.weights || {};

  const pct = (key, fallback) => {
    const raw =
      components[key]?.configured_weight ??
      weights[key] ??
      fallback;
    return `${Math.round(Number(raw) * 100)}%`;
  };

  const buildDim = (key, label, fallbackWeight, fallbackValue) => {
    const comp = components[key];
    const status = comp?.status || 'evaluated';
    const value = comp ? comp.score : fallbackValue;
    return {
      key,
      label,
      weight: `${pct(key, fallbackWeight)} weight`,
      effectiveWeight:
        comp?.effective_weight !== undefined && comp?.status === 'evaluated'
          ? ` (${Math.round(comp.effective_weight * 100)}% effective)`
          : '',
      status,
      value,
      detail: comp?.detail || '',
    };
  };

  const hasSplitSkills = Boolean(components.required_skills || components.preferred_skills);
  const dimensions = hasSplitSkills
    ? [
        buildDim('required_skills', 'Required Skills Match', 0.5, breakdown?.requiredSkills ?? breakdown?.skills ?? 0),
        buildDim('preferred_skills', 'Preferred Skills Match', 0.15, breakdown?.preferredSkills ?? 0),
        buildDim('experience', 'Experience & Seniority Fit', 0.2, breakdown?.experience ?? 0),
        buildDim('education', 'Education & Domain Background', 0.05, breakdown?.education ?? 0),
        buildDim('semantic', 'Semantic Resume-Job Fit', 0.1, breakdown?.impact ?? 0),
      ]
    : [
        buildDim('required_skills', 'Technical & Core Skills', 0.5, breakdown?.skills ?? 0),
        buildDim('experience', 'Experience & Seniority Fit', 0.2, breakdown?.experience ?? 0),
        buildDim('education', 'Education & Domain Background', 0.05, breakdown?.education ?? 0),
        buildDim('semantic', 'Semantic Resume-Job Fit', 0.1, breakdown?.impact ?? 0),
      ];

  return (
    <div className="space-y-4">
      <div className="flex items-baseline justify-between border-b border-[rgba(16,32,25,0.08)] pb-3">
        <div>
          <p className="text-xs font-medium text-[#6C7F75]">
            Weighted Match Calibration
          </p>
          <p className="font-display text-base font-semibold text-[#102019]">
            AI Score Breakdown
          </p>
        </div>
        <div className="text-right">
          <span className="font-display text-2xl font-bold text-[#0B3B2C] tabular-nums">
            {overallScore}%
          </span>
          <p className="text-[11px] text-[#1D6F52]">Overall Alignment</p>
        </div>
      </div>

      <div className="space-y-3.5">
        {dimensions.map((item) => {
          const isUnknown = item.status === 'unknown';
          const isNotRequired = item.status === 'not_required';
          const numericVal =
            item.value === null || item.value === undefined
              ? 0
              : Math.min(100, Math.max(0, Math.round(item.value)));

          return (
            <div key={item.key}>
              <div className="flex items-center justify-between gap-2 text-xs">
                <span className="font-medium text-[#102019]">{item.label}</span>
                <span className="text-[#6C7F75] text-right">
                  {item.weight}
                  {item.effectiveWeight} ·{' '}
                  {isUnknown ? (
                    <strong className="font-mono-tabular text-amber-700">Unknown</strong>
                  ) : isNotRequired ? (
                    <strong className="font-mono-tabular text-[#6C7F75]">Not required</strong>
                  ) : (
                    <strong className="font-mono-tabular text-[#0B3B2C]">
                      {numericVal}%
                    </strong>
                  )}
                </span>
              </div>
              <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-[#EFF5F1]">
                {!isUnknown && !isNotRequired && (
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-[#1D6F52] to-[#52B788] transition-all duration-300"
                    style={{ width: `${numericVal}%` }}
                  />
                )}
              </div>
              {item.detail && (
                <p className="mt-1 text-[11px] text-[#6C7F75]">{item.detail}</p>
              )}
            </div>
          );
        })}
      </div>

      {unknownComponents.length > 0 && (
        <p className="rounded-xl border border-amber-200 bg-amber-50/70 px-3 py-2 text-[11px] text-amber-900">
          Unknown components ({unknownComponents.join(', ')}) were not penalized as missing
          qualifications and should be verified directly during screening.
        </p>
      )}

      {detailedBreakdown?.decision_support_note && (
        <p className="text-[11px] leading-relaxed text-[#6C7F75]">
          {detailedBreakdown.decision_support_note}
        </p>
      )}
    </div>
  );
}
