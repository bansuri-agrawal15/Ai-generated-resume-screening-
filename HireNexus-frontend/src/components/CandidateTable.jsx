import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight } from 'lucide-react';

function RowAvatar({ candidate }) {
  const [imgError, setImgError] = useState(false);
  const initials = candidate.name
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  if (candidate.avatar && !imgError) {
    return (
      <img
        src={candidate.avatar}
        alt={candidate.name}
        referrerPolicy="no-referrer"
        onError={() => setImgError(true)}
        className="h-9 w-9 rounded-full object-cover bg-[#D8F3DC] shrink-0"
      />
    );
  }

  return (
    <span className="inline-flex h-9 w-9 items-center justify-center rounded-full bg-[#D8F3DC] text-xs font-semibold text-[#0B3B2C] shrink-0">
      {initials}
    </span>
  );
}

export default function CandidateTable({
  candidates,
  hasAnyCandidates = true,
  onToggleShortlist,
  onChangeStatus,
  onResetFilters,
}) {
  if (!candidates.length) {
    if (!hasAnyCandidates) {
      return (
        <div className="px-6 py-14 text-center">
          <p className="font-display text-base font-semibold text-[#102019]">
            No candidates screened yet
          </p>
          <p className="mt-1 text-sm text-[#6C7F75]">
            Upload PDF or DOCX resumes for an active job description to see ranked scores and summaries.
          </p>
          <Link
            to="/upload"
            className="mt-4 inline-flex items-center rounded-xl px-4 py-2 text-xs font-medium HireNexus-btn-primary"
          >
            Upload Resumes
          </Link>
        </div>
      );
    }

    return (
      <div className="px-6 py-14 text-center">
        <p className="font-display text-base font-semibold text-[#102019]">
          No candidates match your filters
        </p>
        <p className="mt-1 text-sm text-[#6C7F75]">
          Adjust your search query, role selection, or minimum match threshold.
        </p>
        {onResetFilters && (
          <button
            type="button"
            onClick={onResetFilters}
            className="mt-4 rounded-xl px-4 py-2 text-xs font-medium HireNexus-btn-secondary"
          >
            Reset All Filters
          </button>
        )}
      </div>
    );
  }

  const handleDecisionChange = (candidate, nextStatus) => {
    if (onChangeStatus) {
      onChangeStatus(candidate, nextStatus);
    } else if (onToggleShortlist) {
      onToggleShortlist(candidate);
    }
  };

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-sm">
        <thead>
          <tr className="border-b border-[rgba(16,32,25,0.08)] bg-[#F7F9F7] text-xs font-medium text-[#6C7F75]">
            <th className="px-6 py-3">Rank</th>
            <th className="px-4 py-3">Candidate</th>
            <th className="px-4 py-3">Skills Summary</th>
            <th className="px-4 py-3">Screening</th>
            <th className="px-4 py-3 text-right">AI Match Score</th>
            <th className="px-4 py-3">Decision</th>
            <th className="px-6 py-3 text-right">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[rgba(16,32,25,0.07)]">
          {candidates.map((candidate) => {
            const matchedCount = candidate.matchedSkills?.length || 0;
            const missingCount = candidate.missingSkills?.length || 0;
            const procStatus = candidate.processingStatus || 'completed';

            return (
              <tr
                key={candidate.id}
                className="hover:bg-[#F7F9F7]/75 transition-colors"
              >
                <td className="px-6 py-3.5 font-mono-tabular font-semibold text-[#0B3B2C] whitespace-nowrap">
                  #{candidate.rank}
                  {candidate.isTied ? ' (tie)' : ''}
                </td>

                <td className="px-4 py-3.5">
                  <div className="flex items-center gap-3">
                    <RowAvatar candidate={candidate} />
                    <div className="min-w-0">
                      <Link
                        to={`/candidates/${candidate.id}`}
                        className="font-medium text-[#102019] hover:text-[#0B3B2C] hover:underline truncate block"
                      >
                        {candidate.name}
                      </Link>
                      <p className="text-xs text-[#6C7F75] truncate">
                        {candidate.email || 'Email not provided'}
                      </p>
                    </div>
                  </div>
                </td>

                <td className="px-4 py-3.5 max-w-xs">
                  <p className="text-xs text-[#43574D] truncate">
                    {candidate.skills.slice(0, 4).join(' · ') || 'No skills detected'}
                  </p>
                  <p className="text-[11px] text-[#6C7F75] truncate">
                    {candidate.role} · {matchedCount} matched / {missingCount} missing
                  </p>
                  {(candidate.summary || candidate.missingSkills?.length > 0) && (
                    <p className="mt-0.5 text-[11px] text-[#43574D] truncate">
                      {candidate.summary || `Missing: ${candidate.missingSkills.slice(0, 3).join(', ')}`}
                    </p>
                  )}
                </td>

                <td className="px-4 py-3.5 whitespace-nowrap text-xs">
                  <span
                    className={
                      procStatus === 'completed'
                        ? 'font-medium text-[#1D6F52]'
                        : procStatus === 'failed'
                          ? 'font-medium text-red-700'
                          : 'text-[#6C7F75]'
                    }
                  >
                    {procStatus}
                  </span>
                </td>

                <td className="px-4 py-3.5 text-right whitespace-nowrap">
                  <span className="font-mono-tabular font-semibold text-[#0B3B2C] block">
                    {candidate.matchScore}%
                  </span>
                  {candidate.recommendationBand?.label && (
                    <span className="text-[11px] text-[#6C7F75]">
                      {candidate.recommendationBand.label}
                    </span>
                  )}
                </td>

                <td className="px-4 py-3.5 whitespace-nowrap">
                  <select
                    aria-label={`Decision for ${candidate.name}`}
                    value={candidate.status}
                    onChange={(e) => handleDecisionChange(candidate, e.target.value)}
                    className={`rounded-lg border px-2.5 py-1 text-xs font-medium focus:border-[#1D6F52] focus:outline-none ${
                      candidate.status === 'Shortlisted'
                        ? 'border-[#0B3B2C] bg-[#0B3B2C] text-white'
                        : candidate.status === 'Rejected'
                          ? 'border-red-200 bg-red-50 text-red-800'
                          : 'border-[rgba(16,32,25,0.14)] bg-white text-[#43574D]'
                    }`}
                  >
                    <option value="Shortlisted" className="bg-white text-[#102019]">
                      Shortlisted
                    </option>
                    <option value="In Review" className="bg-white text-[#102019]">
                      In Review
                    </option>
                    <option value="Rejected" className="bg-white text-[#102019]">
                      Rejected
                    </option>
                  </select>
                </td>

                <td className="px-6 py-3.5 text-right whitespace-nowrap">
                  <Link
                    to={`/candidates/${candidate.id}`}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-[#0B3B2C] hover:underline"
                  >
                    <span>View Profile</span>
                    <ArrowUpRight size={14} />
                  </Link>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
