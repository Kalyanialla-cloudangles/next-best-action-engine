import { Phone, Target, Mail } from 'lucide-react';
import type { Agent2Output } from '../types/agent';

interface Props {
  agent2: Agent2Output;
  onChannelAction?: (type: string, label: string) => void;
}

function channelToAction(channel: string): { type: string; label: string; Icon: typeof Phone } | null {
  const c = channel.toLowerCase().trim();
  if (c === 'email' || c === 'send email') return { type: 'EMAIL', label: 'Send Email', Icon: Mail };
  if (c === 'call' || c === 'rm call' || c === 'phone call') return { type: 'CALL', label: 'Call Customer', Icon: Phone };
  return null;
}

export default function RecommendedAction({ agent2, onChannelAction }: Props) {
  const ChannelIcon = Phone;
  const storyParts = agent2.recommendation_story
    .split(/\.(?:\s|$)/)
    .map((s) => s.trim())
    .filter((s) => s.length > 0);

  const channelAction = channelToAction(agent2.channel_strategy.channel);
  const isChannelClickable = !!onChannelAction && !!channelAction;

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-2">
        <Target size={18} className="text-nba-500" />
        <h2 className="text-sm font-semibold text-[#1a1d23]">Recommended Action</h2>
      </div>

      <div className="bg-gradient-to-br from-nba-500 to-blue-700 rounded-xl p-6 md:p-7 shadow-md text-white">
        <p className="text-xs font-semibold uppercase tracking-widest text-blue-100 mb-2">Next Best Action</p>
        <h3 className="text-xl md:text-2xl font-bold mb-4">{agent2.offer_headline}</h3>
        <p className="text-sm text-blue-100 leading-relaxed mb-5">{agent2.offer_description}</p>
        <div className="flex flex-wrap items-center gap-4 text-sm">
          <span className="inline-flex items-center gap-1.5 bg-white/20 rounded-lg px-3 py-1.5 font-medium text-white">
            <ChannelIcon size={14} />
            Channel: {agent2.channel_strategy.channel}
          </span>
        </div>
      </div>

      <div className="card p-6">
        <h3 className="text-xs font-semibold text-surface-muted uppercase tracking-wider mb-4">Recommendation Story</h3>
        <div className="space-y-0">
          {storyParts.map((part, i) => (
            <div key={i} className="flex items-start gap-4">
              <div className="flex flex-col items-center">
                <div className="w-8 h-8 rounded-full bg-nba-500 text-white flex items-center justify-center text-xs font-bold shrink-0">
                  {i + 1}
                </div>
                {i < storyParts.length - 1 && (
                  <div className="w-0.5 h-8 bg-nba-200" />
                )}
              </div>
              <div className="pt-1.5 pb-6">
                <p className="text-sm text-[#1a1d23] leading-relaxed">{part}.</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div>
        <h3 className="text-xs font-semibold text-surface-muted uppercase tracking-wider mb-3">Channel Strategy</h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div
            onClick={() => isChannelClickable && onChannelAction!(channelAction!.type, channelAction!.label)}
            title={isChannelClickable ? `Click to trigger: ${channelAction!.label}` : undefined}
            className={`flex items-start gap-3 p-4 rounded-xl bg-white border shadow-sm transition-all ${
              isChannelClickable
                ? 'border-brand/40 cursor-pointer hover:bg-brand-light hover:border-brand/60 hover:shadow-md'
                : 'border-surface-border cursor-default'
            }`}
          >
            <div className={`w-9 h-9 rounded-lg flex items-center justify-center shrink-0 ${
              isChannelClickable ? 'bg-brand-light text-brand' : 'bg-nba-50 text-nba-600'
            }`}>
              {isChannelClickable ? <channelAction.Icon size={16} /> : <ChannelIcon size={16} />}
            </div>
            <div>
              <p className="text-[10px] text-surface-muted uppercase tracking-wider font-medium">Channel</p>
              <p className="text-sm font-bold text-[#1a1d23] mt-0.5">{agent2.channel_strategy.channel}</p>
              {isChannelClickable && (
                <p className="text-[10px] text-brand mt-1 font-medium">Click to trigger →</p>
              )}
            </div>
          </div>

        </div>
      </div>
    </div>
  );
}
