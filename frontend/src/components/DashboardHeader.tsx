import { Calendar } from 'lucide-react';
import { format } from 'date-fns';

interface Props {
  rmFirstName?: string;
}

function getGreeting(): { text: string; emoji: string } {
  const hour = new Date().getHours();
  if (hour < 12) return { text: 'Good Morning', emoji: '👋' };
  if (hour < 18) return { text: 'Good Afternoon', emoji: '☀️' };
  return { text: 'Good Evening', emoji: '🌙' };
}

export default function DashboardHeader({ rmFirstName = 'RM' }: Props) {
  const { text, emoji } = getGreeting();
  const today = format(new Date(), 'MMMM d, yyyy');

  return (
    <header className="bg-surface border-b border-line px-6 py-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-ink">
            {text}, {rmFirstName}! {emoji}
          </h1>
          <p className="text-sm text-ink-soft mt-1">
            Here are your top opportunities for today.
          </p>
        </div>
        <div className="flex items-center gap-2 px-4 py-1.5 border border-line rounded-full bg-card text-sm text-ink-soft w-fit shrink-0">
          <Calendar size={14} className="text-ink-faint" aria-hidden="true" />
          {today}
        </div>
      </div>
    </header>
  );
}
