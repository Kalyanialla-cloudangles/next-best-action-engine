import { useState } from 'react';
import {
  ChevronDown, ChevronUp, MessageSquare, Lightbulb,
  HelpCircle, ArrowRight, Calendar, Phone, FileText, Copy, Check, Bot,
} from 'lucide-react';

interface TalkingPoint {
  point: string;
  data_reference: string;
}

interface ObjectionPair {
  objection: string;
  response: string;
}

interface FollowUp {
  action: string;
  channel: string;
  timing: string;
  crm_note: string;
}

interface Props {
  openingScript: string;
  talkingPoints: TalkingPoint[];
  objectionPairs: ObjectionPair[];
  followUp: FollowUp;
}

function AccordionSection({
  title, icon, defaultOpen, children,
}: {
  title: string; icon: React.ReactNode; defaultOpen?: boolean; children: React.ReactNode;
}) {
  const [open, setOpen] = useState(defaultOpen ?? false);
  return (
    <div style={{
      background: '#FFFFFF', border: '1px solid #E2E8F0',
      borderRadius: 12, overflow: 'hidden',
    }}>
      <button
        onClick={() => setOpen(!open)}
        style={{
          width: '100%', display: 'flex', alignItems: 'center',
          justifyContent: 'space-between', padding: '14px 18px',
          background: 'none', border: 'none', cursor: 'pointer',
          fontFamily: 'inherit',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{
            width: 32, height: 32, borderRadius: 8,
            background: '#EFF6FF',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            flexShrink: 0,
          }}>
            {icon}
          </div>
          <span style={{ fontSize: 13, fontWeight: 700, color: '#0F172A' }}>{title}</span>
        </div>
        {open
          ? <ChevronUp size={16} color="#94A3B8" />
          : <ChevronDown size={16} color="#94A3B8" />}
      </button>
      {open && (
        <div style={{ padding: '0 18px 18px' }}>
          {children}
        </div>
      )}
    </div>
  );
}

export default function RMConversationGuide({ openingScript, talkingPoints, objectionPairs, followUp }: Props) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(openingScript);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {}
  };

  return (
    <div style={{ fontFamily: 'inherit', color: '#0F172A' }}>

      {/* ── Section header ───────────────────────────────────────────────── */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
        <div style={{
          width: 32, height: 32, borderRadius: 8,
          background: '#EFF6FF', display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          <Bot size={17} color="#2563EB" />
        </div>
        <div>
          <h2 style={{ margin: 0, fontSize: 16, fontWeight: 700, color: '#0F172A' }}>
            RM Conversation Guide
          </h2>
          <p style={{ margin: 0, fontSize: 12, color: '#64748B' }}>
            AI-generated scripts and guidance for your customer conversation
          </p>
        </div>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>

        {/* ── Opening Script ─────────────────────────────────────────────── */}
        <AccordionSection
          title="Opening Script"
          icon={<MessageSquare size={15} color="#2563EB" />}
          defaultOpen
        >
          <div style={{ position: 'relative' }}>
            <div style={{
              background: '#F8FAFC', border: '1px solid #E2E8F0',
              borderRadius: 8, padding: '14px 48px 14px 14px',
              fontSize: 13, color: '#374151', lineHeight: 1.7,
            }}>
              {openingScript}
            </div>
            <button
              onClick={handleCopy}
              style={{
                position: 'absolute', top: 10, right: 10,
                width: 30, height: 30, borderRadius: 6,
                background: '#fff', border: '1px solid #E2E8F0',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                cursor: 'pointer',
              }}
              title="Copy Script"
            >
              {copied
                ? <Check size={13} color="#059669" />
                : <Copy size={13} color="#64748B" />}
            </button>
          </div>
        </AccordionSection>

        {/* ── Talking Points ─────────────────────────────────────────────── */}
        <AccordionSection
          title="Talking Points"
          icon={<Lightbulb size={15} color="#2563EB" />}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {talkingPoints.map((tp, i) => (
              <div key={i} style={{
                display: 'flex', alignItems: 'flex-start', gap: 12,
                background: '#F8FAFC', border: '1px solid #E2E8F0',
                borderRadius: 8, padding: '12px 14px',
              }}>
                <div style={{
                  width: 24, height: 24, borderRadius: '50%',
                  background: '#2563EB', color: '#fff', flexShrink: 0,
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  fontSize: 11, fontWeight: 700,
                }}>
                  {i + 1}
                </div>
                <div>
                  <p style={{ margin: '0 0 3px', fontSize: 13, fontWeight: 600, color: '#0F172A' }}>
                    {tp.point}
                  </p>
                  <p style={{ margin: 0, fontSize: 11, color: '#64748B' }}>
                    <span style={{ fontWeight: 600 }}>Data Source:</span> {tp.data_reference}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </AccordionSection>

        {/* ── Objection Handling ─────────────────────────────────────────── */}
        <AccordionSection
          title="Objection Handling"
          icon={<HelpCircle size={15} color="#2563EB" />}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            {objectionPairs.map((op, i) => (
              <div key={i} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <div style={{
                  background: '#FFF5F5', border: '1px solid #FED7D7',
                  borderRadius: 8, padding: '12px 14px',
                }}>
                  <p style={{ margin: '0 0 6px', fontSize: 10, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.06em', color: '#DC2626' }}>
                    Customer Objection
                  </p>
                  <p style={{ margin: 0, fontSize: 12, color: '#7F1D1D', lineHeight: 1.6 }}>
                    {op.objection}
                  </p>
                </div>
                <div style={{
                  background: '#F0FDF4', border: '1px solid #BBF7D0',
                  borderRadius: 8, padding: '12px 14px',
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 5, marginBottom: 6 }}>
                    <ArrowRight size={11} color="#059669" />
                    <p style={{ margin: 0, fontSize: 10, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.06em', color: '#059669' }}>
                      Suggested Response
                    </p>
                  </div>
                  <p style={{ margin: 0, fontSize: 12, color: '#14532D', lineHeight: 1.6 }}>
                    {op.response}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </AccordionSection>

        {/* ── Follow-Up Recommendation ───────────────────────────────────── */}
        <AccordionSection
          title="Follow-Up Recommendation"
          icon={<Calendar size={15} color="#2563EB" />}
        >
          {/* 3 stat cards */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12, marginBottom: 14 }}>
            <div style={{
              background: '#F8FAFC', border: '1px solid #E2E8F0',
              borderRadius: 8, padding: '12px 14px',
              display: 'flex', alignItems: 'flex-start', gap: 10,
            }}>
              <div style={{ width: 32, height: 32, borderRadius: 8, background: '#EFF6FF', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                <FileText size={14} color="#2563EB" />
              </div>
              <div>
                <p style={{ margin: '0 0 2px', fontSize: 10, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.06em', color: '#94A3B8' }}>Action</p>
                <p style={{ margin: 0, fontSize: 12, fontWeight: 700, color: '#0F172A', lineHeight: 1.4 }}>{followUp.action}</p>
              </div>
            </div>
            <div style={{
              background: '#F8FAFC', border: '1px solid #E2E8F0',
              borderRadius: 8, padding: '12px 14px',
              display: 'flex', alignItems: 'flex-start', gap: 10,
            }}>
              <div style={{ width: 32, height: 32, borderRadius: 8, background: '#F0FDF4', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                <Phone size={14} color="#059669" />
              </div>
              <div>
                <p style={{ margin: '0 0 2px', fontSize: 10, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.06em', color: '#94A3B8' }}>Channel</p>
                <p style={{ margin: 0, fontSize: 12, fontWeight: 700, color: '#0F172A' }}>{followUp.channel}</p>
              </div>
            </div>
          </div>


          {/* CRM Note */}
          <div style={{
            background: '#FFFBEB', border: '1px solid #FDE68A',
            borderRadius: 8, padding: '12px 14px',
          }}>
            <p style={{ margin: '0 0 4px', fontSize: 10, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.06em', color: '#D97706' }}>
              CRM Note
            </p>
            <p style={{ margin: 0, fontSize: 12, color: '#92400E', lineHeight: 1.6 }}>
              {followUp.crm_note}
            </p>
          </div>
        </AccordionSection>

      </div>
    </div>
  );
}
