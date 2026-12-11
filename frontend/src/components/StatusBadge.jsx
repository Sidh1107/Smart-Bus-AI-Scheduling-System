export default function StatusBadge({ status }) {
  const styles = {
    Normal: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    'High Occupancy': 'bg-amber-50 text-amber-700 border-amber-200',
    Overcrowded: 'bg-rose-50 text-rose-700 border-rose-200',
    'No Service': 'bg-slate-100 text-slate-700 border-slate-300',
  };

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border whitespace-nowrap ${
        styles[status] || styles['No Service']
      }`}
    >
      {status}
    </span>
  );
}
