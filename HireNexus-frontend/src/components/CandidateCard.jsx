import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Bookmark, ArrowUpRight } from 'lucide-react';

export default function CandidateCard({ candidate, onToggleShortlist, onChangeStatus }) {
  const [imgError, setImgError] = useState(false);

  const initials = candidate.name
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const isShortlisted = candidate.status === 'Shortlisted';

  return (
    <article className="HireNexus-card flex flex-col justify-between p-5 transition-colors hover:border-[#52B788]">
      <div>
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            {candidate.avatar && !imgError ? (
              <img
                src={candidate.avatar}
                alt={candidate.name}
                referrerPolicy="no-referrer"
                onError={() => setImgError(true)}
                className="h-11 w-11 rounded-full object-cover bg-[#D8F3DC] shrink-0"
              />
            ) : (
              <span className="inline-flex h-11 w-11 items-center justify-center rounded-full bg-[#D8F3DC] text-xs font-semibold text-[#0B3B2C] shrink-0">
                {initials}
              </span>
            )}

            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className="font-mono-tabular text-xs font-semibold text-[#1D6F52]">
                  #{candidate.rank}
                </span>
                <h3 className="font-display text-base font-semibold text-[#102019] truncate">
                  {candidate.name}
                </h3>
              </div>
              <p className="text-xs text-[#6C7F75] truncate">
                {candidate.email || 'Email not provided'}
              </p>
            </div>
          </div>

          <div className="text-right shrink-0">
            <p className="font-mono-tabular text-lg font-bold text-[#0B3B2C]">
              {candidate.matchScore}%
            </p>
            <p className="text-[11px] text-[#6C7F75]">
              {candidate.recommendationBand?.label || 'Match'}
            </p>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-[#43574D]">
          <span className="font-medium text-[#102019]">{candidate.role}</span>
          <span aria-hidden="true">·</span>
          <span className="tabular-nums">{candidate.experience}</span>
          <span aria-hidden="true">·</span>
          <span className={isShortlisted ? 'font-medium text-[#0B3B2C]' : ''}>
            {candidate.status}
          </span>
        </div>

        <p className="mt-3 text-xs text-[#43574D] leading-relaxed">
          {candidate.skills.slice(0, 5).join(' · ') || 'No skills extracted'}
        </p>

        {candidate.summary && (
          <p className="mt-2 text-xs text-[#6C7F75] line-clamp-2">
            {candidate.summary}
          </p>
        )}
      </div>

      <div className="mt-5 flex items-center justify-between gap-2 border-t border-[rgba(16,32,25,0.08)] pt-4">
        {onChangeStatus ? (
          <select
            aria-label={`Decision for ${candidate.name}`}
            value={candidate.status}
            onChange={(e) => onChangeStatus(candidate, e.target.value)}
            className={`rounded-lg border px-2.5 py-1.5 text-xs font-medium focus:border-[#1D6F52] focus:outline-none ${
              isShortlisted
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
        ) : (
          <button
            type="button"
            onClick={() => onToggleShortlist(candidate)}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
              isShortlisted
                ? 'bg-[#0B3B2C] text-white hover:bg-[#0D3A2B]'
                : 'border border-[rgba(16,32,25,0.14)] bg-white text-[#0B3B2C] hover:bg-[#EFF5F1]'
            }`}
          >
            <Bookmark size={13} />
            <span>{isShortlisted ? 'Shortlisted' : 'Shortlist'}</span>
          </button>
        )}

        <Link
          to={`/candidates/${candidate.id}`}
          className="inline-flex items-center gap-1 text-xs font-semibold text-[#0B3B2C] hover:underline whitespace-nowrap"
        >
          <span>View Profile</span>
          <ArrowUpRight size={14} />
        </Link>
      </div>
    </article>
  );
}
