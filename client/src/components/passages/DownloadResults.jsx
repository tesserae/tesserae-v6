import { saveCsv } from '../../utils/themeResultsCsv';

/**
 * The "Download results" button of Theme Search. `build` returns the file's
 * text when pressed, so the date and time in the file are those of the save,
 * and `filename` names the file. The look is the two-text comparison's
 * download button, which Intertext Search's Export CSV also wears.
 */
export default function DownloadResults({ build, filename, className = '' }) {
  return (
    <button
      type="button"
      onClick={() => saveCsv(filename, build())}
      title="A file with the question, the scope, the date, the corpus version, the link, the confidence rating and one row per passage shown"
      className={`text-xs font-semibold text-gray-700 border border-gray-300 bg-white
                  rounded px-3 py-1.5 hover:bg-gray-50 ${className}`}
    >
      Download results
    </button>
  );
}
