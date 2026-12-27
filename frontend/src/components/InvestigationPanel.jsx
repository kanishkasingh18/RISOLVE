import React, { useState, useEffect, useCallback } from 'react';
import {
  fetchInvestigation,
  fetchReasoning,
  fetchResolution,
  fetchCase,
  fetchCaseIntelligence,
  investigateCase,
  recordHumanDecision,
  recordFinalOutcome,
  fetchAuditTrail,
  askCopilot,
} from '../api/api';
import { UserRole, hasRole } from '../api/auth';
import { useRealtime } from '../realtime/useRealtime';
import {
  RiskLevelBadge,
  CaseStatusBadge,
  SimulatedBadge,
  RiskScoreGauge,
} from './ui/RiskPrimitives';
import {
  ShieldAlert,
  ShieldCheck,
  HelpCircle,
  ChevronLeft,
  Loader2,
  ClipboardCopy,
  FileText,
  UserCheck,
  Sparkles,
  AlertCircle,
  History,
  Check,
  Send,
  Bot,
  Scale,
  Zap,
  Lock,
  CheckCircle2,
} from 'lucide-react';

const getDecisionBucket = (actionStr) => {
  if (!actionStr) return 'UNKNOWN';
  const act = actionStr.toUpperCase();
  if (act.includes('ALLOW') || act.includes('LOW_RISK')) return 'ALLOW';
  if (act.includes('VERIF') || act.includes('LOGS')) return 'REQUEST_VERIFICATION';
  if (act.includes('REVIEW') || act.includes('HOLD')) return 'MANUAL_REVIEW';
  if (act.includes('ESCALATE')) return 'ESCALATE';
  if (act.includes('CONFIRM') || act.includes('HIGH_RISK') || act.includes('BLOCK')) return 'CONFIRM_RISK';
  return act;
};

export default function InvestigationPanel({ transactionId, currentUser, onClose }) {
  const isAnalystOrHigher = hasRole(currentUser?.role, UserRole.RISK_ANALYST);
  const { lastEvent } = useRealtime();

  const [caseData, setCaseData] = useState(null);
  const [investigation, setInvestigation] = useState(null);
  const [reasoning, setReasoning] = useState(null);
  const [resolution, setResolution] = useState(null);
  const [caseIntelligence, setCaseIntelligence] = useState(null);
  const [auditTrail, setAuditTrail] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [investigatingStep, setInvestigatingStep] = useState(0);

  const [draftCopied, setDraftCopied] = useState(false);
  const [draftContent, setDraftContent] = useState('');

  // Human Decision & Outcome States
  const [selectedDecision, setSelectedDecision] = useState('MANUAL_REVIEW');
  const [decisionReason, setDecisionReason] = useState('');
  const [overrideReason, setOverrideReason] = useState('');
  const [confirmingDecision, setConfirmingDecision] = useState(false);
  const [submittingDecision, setSubmittingDecision] = useState(false);
  const [decisionError, setDecisionError] = useState(null);
  const [decisionSuccess, setDecisionSuccess] = useState(null);

  const [selectedOutcome, setSelectedOutcome] = useState('PENDING');
  const [submittingOutcome, setSubmittingOutcome] = useState(false);
  const [outcomeSuccess, setOutcomeSuccess] = useState(null);

  // Copilot States
  const [copilotQuestion, setCopilotQuestion] = useState('');
  const [lastAskedQuestion, setLastAskedQuestion] = useState('');
  const [copilotResponse, setCopilotResponse] = useState(null);
  const [copilotLoading, setCopilotLoading] = useState(false);
  const [copilotError, setCopilotError] = useState(null);

  const refreshAuditTrail = useCallback(async () => {
    try {
      const trail = await fetchAuditTrail(transactionId);
      setAuditTrail(trail);
    } catch (e) {
      console.warn('Failed to fetch audit trail:', e);
    }
  }, [transactionId]);

  useEffect(() => {
    if (!lastEvent || !transactionId) return;
    if (lastEvent.transaction_id === transactionId) {
      refreshAuditTrail();
      fetchCase(transactionId).then(setCaseData).catch(() => {});
    }
  }, [lastEvent, transactionId, refreshAuditTrail]);

  const loadFullInvestigationDetails = useCallback(async () => {
    const [inv, reas, resPlan] = await Promise.all([
      fetchInvestigation(transactionId),
      fetchReasoning(transactionId),
      fetchResolution(transactionId),
    ]);
    setInvestigation(inv);
    setReasoning(reas);
    setResolution(resPlan);
    setDraftContent(resPlan.draft_response || '');
    try {
      const intel = await fetchCaseIntelligence(transactionId);
      setCaseIntelligence(intel);
    } catch {
      setCaseIntelligence(null);
    }
    refreshAuditTrail();
  }, [transactionId, refreshAuditTrail]);

  useEffect(() => {
    async function loadData() {
      setLoading(true);
      setError(null);
      setInvestigatingStep(0);
      setDecisionSuccess(null);
      setOutcomeSuccess(null);
      setConfirmingDecision(false);
      try {
        const c = await fetchCase(transactionId);
        setCaseData(c);
        if (c.human_decision) setSelectedDecision(c.human_decision);
        if (c.decision_reason) setDecisionReason(c.decision_reason);
        if (c.override_reason) setOverrideReason(c.override_reason);
        if (c.final_outcome) setSelectedOutcome(c.final_outcome);

        if (c.status === 'REVIEW_READY' || c.status === 'REVIEWED') {
          await loadFullInvestigationDetails();
        } else {
          setInvestigation(null);
          setReasoning(null);
          setResolution(null);
          setCaseIntelligence(null);
          refreshAuditTrail();
        }
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    if (transactionId) loadData();
  }, [transactionId, loadFullInvestigationDetails, refreshAuditTrail]);

  const handleInvestigate = async () => {
    try {
      setError(null);
      setCaseData((prev) => (prev ? { ...prev, status: 'INVESTIGATING' } : prev));
      setInvestigatingStep(1);
      const res = await investigateCase(transactionId);
      setCaseData(res);

      setInvestigatingStep(2);
      const inv = await fetchInvestigation(transactionId);
      setInvestigation(inv);

      setInvestigatingStep(3);
      const reas = await fetchReasoning(transactionId);
      setReasoning(reas);

      setInvestigatingStep(4);
      const resPlan = await fetchResolution(transactionId);
      setResolution(resPlan);
      setDraftContent(resPlan.draft_response || '');

      setInvestigatingStep(5);
      try {
        const intel = await fetchCaseIntelligence(transactionId);
        setCaseIntelligence(intel);
      } catch {
        setCaseIntelligence(null);
      }
      refreshAuditTrail();
    } catch (err) {
      setError(err.message);
    } finally {
      setInvestigatingStep(0);
    }
  };

  const isOverride =
    Boolean(reasoning) && getDecisionBucket(selectedDecision) !== getDecisionBucket(reasoning.recommended_next_step);
  const isConsequentialDecision = selectedDecision === 'CONFIRM_RISK' || isOverride;

  const handleRequestDecisionSubmit = () => {
    setDecisionError(null);
    setDecisionSuccess(null);
    if (isOverride && !overrideReason) {
      setDecisionError('Override reason is mandatory when human decision differs from AI recommendation.');
      return;
    }
    if (isConsequentialDecision && !confirmingDecision) {
      setConfirmingDecision(true);
      return;
    }
    executeRecordDecision();
  };

  const executeRecordDecision = async () => {
    setSubmittingDecision(true);
    setDecisionError(null);
    setDecisionSuccess(null);
    try {
      const res = await recordHumanDecision(transactionId, {
        human_decision: selectedDecision,
        decision_reason: decisionReason,
        override_reason: isOverride ? overrideReason : null,
      });
      setCaseData(res);
      setConfirmingDecision(false);
      setDecisionSuccess(`Decision "${res.human_decision}" recorded and logged to audit trail.`);
      refreshAuditTrail();
    } catch (err) {
      setDecisionError(err.message);
    } finally {
      setSubmittingDecision(false);
    }
  };

  const handleRecordOutcome = async () => {
    setSubmittingOutcome(true);
    setOutcomeSuccess(null);
    setDecisionError(null);
    try {
      const res = await recordFinalOutcome(transactionId, selectedOutcome);
      setCaseData(res);
      setOutcomeSuccess(`Final outcome updated to "${res.final_outcome}".`);
      refreshAuditTrail();
    } catch (err) {
      setDecisionError('Failed to submit outcome: ' + err.message);
    } finally {
      setSubmittingOutcome(false);
    }
  };

  const handleAskCopilot = async (qString) => {
    const query = qString || copilotQuestion;
    if (!query || !query.trim()) return;
    const trimmed = query.trim();
    setCopilotLoading(true);
    setCopilotError(null);
    try {
      const res = await askCopilot(transactionId, trimmed);
      setLastAskedQuestion(trimmed);
      setCopilotResponse(res);
      setCopilotQuestion(trimmed);
      refreshAuditTrail();
    } catch (err) {
      setCopilotError(err.message || 'Copilot query failed.');
    } finally {
      setCopilotLoading(false);
    }
  };

  const handleCopyDraft = () => {
    navigator.clipboard.writeText(draftContent);
    setDraftCopied(true);
    setTimeout(() => setDraftCopied(false), 2000);
  };

  const isHeroCase = transactionId === 'DEMO-RS-004';
  const isSimulated = transactionId?.startsWith('SIM-TX-');

  if (loading) {
    return (
      <div className="bg-white border border-[#E2ECE7] rounded-2xl p-12 flex flex-col items-center justify-center text-[#5A7168]">
        <Loader2 className="w-8 h-8 animate-spin text-[#0D5C43] mb-3" />
        <p className="text-xs font-medium">Loading transaction case context...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-4">
        <button
          onClick={onClose}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#0D5C43] hover:underline cursor-pointer"
        >
          <ChevronLeft className="w-4 h-4" /> Back to Queue
        </button>
        <div className="p-6 bg-rose-50 border border-rose-200 rounded-2xl text-rose-700">
          <div className="flex items-center gap-2 font-bold mb-1">
            <AlertCircle className="w-5 h-5" /> Failed to Load Case Context
          </div>
          <p className="text-xs">{error}</p>
        </div>
      </div>
    );
  }

  const mlProb = investigation ? Math.round(investigation.risk_assessment.risk_probability * 100) : 0;
  const isConflict = Boolean(investigation?.conflicting_evidence);
  const txCtx = investigation?.transaction_context || {};

  return (
    <div className="space-y-5">
      {/* Top Action & Case Header Bar */}
      <div className="bg-white border border-[#E2ECE7] rounded-2xl p-4 sm:p-5 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3 flex-wrap">
          <button
            onClick={onClose}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-[#F4F8F6] hover:bg-[#E7F1EC] border border-[#E2ECE7] text-xs font-semibold text-[#0F2922] transition cursor-pointer"
          >
            <ChevronLeft className="w-4 h-4" /> Back
          </button>

          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h2 className="text-lg font-bold text-[#0F2922] font-mono">{transactionId}</h2>
              {investigation && <RiskLevelBadge probability={investigation.risk_assessment.risk_probability} />}
              <CaseStatusBadge status={caseData?.status} />
              {isSimulated && <SimulatedBadge />}
              {isHeroCase && (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200 text-[11px] font-semibold">
                  <Sparkles className="w-3 h-3" /> Hero Case
                </span>
              )}
            </div>
            <p className="text-xs text-[#5A7168] mt-0.5">
              Transaction Investigation &amp; Human-in-the-Loop Resolution
            </p>
          </div>
        </div>

        {caseData?.status === 'NEW' && (
          <button
            onClick={handleInvestigate}
            disabled={investigatingStep > 0 || !isAnalystOrHigher}
            title={!isAnalystOrHigher ? 'Requires Risk Analyst role or higher' : ''}
            className="px-4 py-2.5 bg-[#0D5C43] hover:bg-[#0A4A36] disabled:opacity-50 text-white font-semibold text-xs rounded-xl shadow-sm transition inline-flex items-center gap-2 cursor-pointer"
          >
            {investigatingStep > 0 ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Running Investigation...</span>
              </>
            ) : (
              <>
                <Zap className="w-4 h-4" />
                <span>Trigger AI Risk Investigation</span>
              </>
            )}
          </button>
        )}
      </div>

      {/* Investigation Progress Bar */}
      {investigatingStep > 0 && (
        <div className="bg-white border border-[#E2ECE7] rounded-2xl p-4 shadow-sm space-y-2.5">
          <p className="text-xs font-semibold text-[#0D5C43] flex items-center gap-2">
            <Loader2 className="w-4 h-4 animate-spin" /> Running Risk Investigation Pipeline...
          </p>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-[11px] font-medium">
            {['1. Tx Retrieved', '2. ML Scoring', '3. Evidence Engine', '4. AI Reasoning', '5. Resolution Plan'].map(
              (label, i) => (
                <div
                  key={label}
                  className={`p-2 rounded-xl border text-center ${
                    investigatingStep >= i + 1
                      ? 'bg-emerald-50 text-[#0D5C43] border-emerald-200 font-semibold'
                      : 'bg-[#F8FBFA] text-[#8CA39A] border-[#E2ECE7]'
                  }`}
                >
                  {label}
                </div>
              )
            )}
          </div>
        </div>
      )}

      {/* State 1: NEW (Uninvestigated) */}
      {caseData?.status === 'NEW' && (
        <div className="bg-white border border-[#E2ECE7] rounded-2xl p-10 text-center space-y-3 shadow-sm">
          <div className="w-12 h-12 rounded-2xl bg-emerald-50 border border-emerald-200 text-[#0D5C43] flex items-center justify-center mx-auto">
            <Zap className="w-6 h-6" />
          </div>
          <h3 className="text-base font-bold text-[#0F2922]">Investigation Not Yet Started</h3>
          <p className="text-xs text-[#5A7168] max-w-md mx-auto leading-relaxed">
            This transaction has raw ML telemetry, but contextual evidence, AI reasoning, and resolution guidance have not been generated yet.
          </p>
          {isAnalystOrHigher ? (
            <button
              onClick={handleInvestigate}
              disabled={investigatingStep > 0}
              className="mt-2 px-5 py-2.5 bg-[#0D5C43] hover:bg-[#0A4A36] text-white font-semibold text-xs rounded-xl shadow-sm transition inline-flex items-center gap-2 cursor-pointer"
            >
              <Zap className="w-4 h-4" />
              <span>Trigger Risk Investigation</span>
            </button>
          ) : (
            <p className="text-xs text-amber-700 font-medium inline-flex items-center gap-1.5 mt-2">
              <Lock className="w-3.5 h-3.5" /> Read-only role cannot initiate investigations.
            </p>
          )}
        </div>
      )}

      {/* State 2: REVIEW_READY / REVIEWED */}
      {(caseData?.status === 'REVIEW_READY' || caseData?.status === 'REVIEWED') && (
        <>
          {/* Conflicting Evidence Banner */}
          {isConflict && (
            <div className="p-4 bg-amber-50 border border-amber-200 rounded-2xl flex items-start gap-3">
              <div className="p-2 bg-amber-100 text-amber-700 rounded-xl shrink-0">
                <Scale className="w-5 h-5" />
              </div>
              <div className="flex-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h4 className="text-xs font-bold text-amber-900 uppercase tracking-wide">
                    Conflicting Risk &amp; Trust Signals Detected
                  </h4>
                  <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-800 font-semibold">
                    Human Review Recommended
                  </span>
                </div>
                <p className="text-xs text-amber-800 mt-1 leading-relaxed">
                  ML model assigns a {mlProb}% risk probability, while customer profile exhibits strong trust indicators. Review both sides before deciding.
                </p>
              </div>
            </div>
          )}

          {/* Top 3-Column Stitch Summary Row */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* 1. Transaction Overview */}
            <div className="lg:col-span-4 bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-3">
              <h3 className="text-sm font-bold text-[#0F2922] border-b border-[#EEF4F1] pb-2.5">
                Transaction Overview
              </h3>
              <div className="space-y-2 text-xs">
                <div className="flex justify-between">
                  <span className="text-[#5A7168]">Amount</span>
                  <span className="font-mono font-bold text-[#0F2922]">
                    ₹{Number(txCtx.amount ?? 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#5A7168]">Date &amp; Time</span>
                  <span className="font-medium text-[#0F2922]">
                    {txCtx.timestamp ? new Date(txCtx.timestamp).toLocaleString() : 'N/A'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#5A7168]">Payment Method</span>
                  <span className="font-mono font-semibold text-[#0F2922]">{txCtx.payment_method || 'N/A'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#5A7168]">Location (IP / Customer)</span>
                  <span className="font-medium text-[#0F2922]">
                    {txCtx.ip_country || '—'} / {txCtx.customer_country || '—'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#5A7168]">Decision Status</span>
                  <span className="font-semibold text-[#0D5C43]">
                    {caseData?.human_decision ? `${caseData.human_decision} (${caseData.final_outcome || 'PENDING'})` : 'Pending Human Review'}
                  </span>
                </div>
              </div>
            </div>

            {/* 2. Risk Score Gauge */}
            <div className="lg:col-span-3 bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm flex flex-col items-center justify-center">
              <RiskScoreGauge scorePct={mlProb} />
            </div>

            {/* 3. Risk Indicators & AI Explanation */}
            <div className="lg:col-span-5 bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm flex flex-col justify-between space-y-3">
              <div>
                <div className="flex items-center justify-between border-b border-[#EEF4F1] pb-2.5 mb-3">
                  <h3 className="text-sm font-bold text-[#0F2922] flex items-center gap-1.5">
                    <Bot className="w-4 h-4 text-[#0D5C43]" /> AI Risk Explanation
                  </h3>
                  <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 text-[#0D5C43] border border-emerald-200 text-[11px] font-semibold">
                    {reasoning?.recommended_next_step?.replace(/_/g, ' ') || 'MANUAL REVIEW'}
                  </span>
                </div>
                <p className="text-xs text-[#0F2922] leading-relaxed">
                  {reasoning?.reasoning || reasoning?.risk_summary || 'AI risk assessment unavailable.'}
                </p>
              </div>

              {caseIntelligence && (
                <div className="p-3 rounded-xl bg-[#F8FBFA] border border-[#E2ECE7] text-xs space-y-1">
                  <div className="flex items-center justify-between font-semibold text-[#0F2922]">
                    <span>Case Priority Score</span>
                    <span className="font-mono text-[#0D5C43]">
                      {caseIntelligence.case_priority_score}/100 ({caseIntelligence.priority_level})
                    </span>
                  </div>
                  <p className="text-[11px] text-[#5A7168]">{caseIntelligence.historical_case_summary}</p>
                </div>
              )}
            </div>
          </div>

          {/* Supporting Evidence Side-by-Side */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* Risk Evidence */}
            <div className="bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-3">
              <div className="flex items-center justify-between border-b border-[#EEF4F1] pb-3">
                <h3 className="text-sm font-bold text-[#0F2922] flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 text-rose-500" />
                  Risk Indicators ({investigation?.risk_evidence?.length || 0})
                </h3>
                <span className="text-[11px] font-semibold text-rose-600">Model Concerns</span>
              </div>
              {!investigation?.risk_evidence?.length ? (
                <p className="text-xs text-[#5A7168] py-4 text-center">No risk signals triggered.</p>
              ) : (
                <div className="space-y-2.5">
                  {investigation.risk_evidence.map((item, idx) => (
                    <div key={idx} className="p-3 rounded-xl bg-rose-50/50 border border-rose-200/80 space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold text-[#0F2922] capitalize">
                          {item.type?.replace(/_/g, ' ')}
                        </span>
                        <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-rose-100 text-rose-700">
                          {item.severity || 'high'}
                        </span>
                      </div>
                      <p className="text-xs text-[#5A7168]">{item.description}</p>
                      {item.value && (
                        <div className="text-[11px] font-mono text-[#0F2922] pt-1">Observed: {item.value}</div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Trust Evidence */}
            <div className="bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-3">
              <div className="flex items-center justify-between border-b border-[#EEF4F1] pb-3">
                <h3 className="text-sm font-bold text-[#0F2922] flex items-center gap-2">
                  <ShieldCheck className="w-4 h-4 text-emerald-600" />
                  Trust Indicators ({investigation?.trust_evidence?.length || 0})
                </h3>
                <span className="text-[11px] font-semibold text-emerald-700">Customer Reputation</span>
              </div>
              {!investigation?.trust_evidence?.length ? (
                <p className="text-xs text-[#5A7168] py-4 text-center">No strong trust signals recorded.</p>
              ) : (
                <div className="space-y-2.5">
                  {investigation.trust_evidence.map((item, idx) => (
                    <div key={idx} className="p-3 rounded-xl bg-emerald-50/50 border border-emerald-200/80 space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold text-[#0F2922] capitalize">
                          {item.type?.replace(/_/g, ' ')}
                        </span>
                        <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700">
                          {item.severity || 'verified'}
                        </span>
                      </div>
                      <p className="text-xs text-[#5A7168]">{item.description}</p>
                      {item.value && (
                        <div className="text-[11px] font-mono text-[#0F2922] pt-1">Observed: {item.value}</div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Resolution Center + Human Decision */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* Resolution Center */}
            <div className="lg:col-span-7 bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-4">
              <div className="flex items-center justify-between border-b border-[#EEF4F1] pb-3">
                <h3 className="text-sm font-bold text-[#0F2922] flex items-center gap-2">
                  <FileText className="w-4 h-4 text-[#0D5C43]" /> Resolution Guidance &amp; Draft
                </h3>
                <button
                  onClick={handleCopyDraft}
                  className="px-3 py-1.5 rounded-lg bg-[#F4F8F6] hover:bg-[#E7F1EC] border border-[#E2ECE7] text-xs font-semibold text-[#0F2922] inline-flex items-center gap-1.5 cursor-pointer"
                >
                  {draftCopied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <ClipboardCopy className="w-3.5 h-3.5" />}
                  <span>{draftCopied ? 'Copied' : 'Copy Draft'}</span>
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 p-3 rounded-xl bg-[#F8FBFA] border border-[#E2ECE7] text-xs">
                <div>
                  <span className="text-[10px] font-semibold text-[#5A7168] uppercase block">Priority</span>
                  <span className="font-bold text-[#0F2922]">{resolution?.priority || 'MEDIUM'}</span>
                </div>
                <div>
                  <span className="text-[10px] font-semibold text-[#5A7168] uppercase block">Completeness</span>
                  <span className="font-bold text-[#0D5C43]">{resolution?.evidence_completeness || 'N/A'}</span>
                </div>
                <div>
                  <span className="text-[10px] font-semibold text-[#5A7168] uppercase block">Recommended</span>
                  <span className="font-bold text-[#0F2922]">
                    {resolution?.recommended_action?.replace(/_/g, ' ') || 'REVIEW'}
                  </span>
                </div>
              </div>

              {resolution?.missing_evidence?.length > 0 && (
                <div className="p-3 rounded-xl bg-amber-50/70 border border-amber-200 text-xs space-y-1">
                  <span className="text-[11px] font-bold text-amber-800 uppercase flex items-center gap-1">
                    <HelpCircle className="w-3.5 h-3.5" /> Missing Information
                  </span>
                  <ul className="list-disc list-inside text-amber-900 space-y-0.5">
                    {resolution.missing_evidence.map((m, idx) => (
                      <li key={idx}>{m.replace(/_/g, ' ')}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-[#0F2922] mb-1.5">
                  Reviewer Draft Response (Editable)
                </label>
                <textarea
                  rows={4}
                  value={draftContent}
                  onChange={(e) => setDraftContent(e.target.value)}
                  className="w-full p-3 bg-[#F8FBFA] border border-[#D4E3DC] rounded-xl text-xs text-[#0F2922] focus:outline-none focus:border-[#0D5C43]"
                />
              </div>
            </div>

            {/* Human Decision Control */}
            <div className="lg:col-span-5 bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-4">
              <h3 className="text-sm font-bold text-[#0F2922] border-b border-[#EEF4F1] pb-3 flex items-center gap-2">
                <UserCheck className="w-4 h-4 text-[#0D5C43]" /> Human Decision &amp; Outcome
              </h3>

              {decisionError && (
                <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">
                  {decisionError}
                </div>
              )}
              {decisionSuccess && (
                <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  <span>{decisionSuccess}</span>
                </div>
              )}
              {outcomeSuccess && (
                <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  <span>{outcomeSuccess}</span>
                </div>
              )}

              <div className="space-y-3">
                <div>
                  <label className="block text-[11px] font-semibold text-[#5A7168] uppercase mb-1.5">
                    Select Decision
                  </label>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                    {[
                      { id: 'ALLOW', label: 'Allow (Safe)' },
                      { id: 'REQUEST_VERIFICATION', label: 'Req. Verify' },
                      { id: 'MANUAL_REVIEW', label: 'Manual Review' },
                      { id: 'HOLD_FOR_EVIDENCE', label: 'Hold Evidence' },
                      { id: 'ESCALATE', label: 'Escalate' },
                      { id: 'CONFIRM_RISK', label: 'Confirm Risk' },
                    ].map((item) => (
                      <button
                        key={item.id}
                        type="button"
                        onClick={() => {
                          setSelectedDecision(item.id);
                          setConfirmingDecision(false);
                        }}
                        disabled={!isAnalystOrHigher}
                        className={`py-2 px-2 rounded-xl text-[11px] font-semibold border transition cursor-pointer ${
                          selectedDecision === item.id
                            ? item.id === 'CONFIRM_RISK'
                              ? 'bg-rose-600 text-white border-rose-600'
                              : 'bg-[#0D5C43] text-white border-[#0D5C43]'
                            : 'bg-[#F8FBFA] text-[#0F2922] border-[#D4E3DC] hover:bg-[#E7F1EC]'
                        } disabled:opacity-50`}
                      >
                        {item.label}
                      </button>
                    ))}
                  </div>
                </div>

                {isOverride && (
                  <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 space-y-1.5">
                    <label className="block text-[11px] font-bold text-amber-900 uppercase">
                      Mandatory Override Reason
                    </label>
                    <select
                      value={overrideReason}
                      onChange={(e) => setOverrideReason(e.target.value)}
                      disabled={!isAnalystOrHigher}
                      className="w-full p-2 bg-white border border-amber-300 rounded-lg text-xs text-[#0F2922]"
                    >
                      <option value="">-- Select Override Justification --</option>
                      <option value="STRONG_TRUST_EVIDENCE">Strong Trust Evidence</option>
                      <option value="INSUFFICIENT_RISK_EVIDENCE">Insufficient Risk Evidence</option>
                      <option value="CUSTOMER_VERIFIED">Customer Verified Out-of-Band</option>
                      <option value="ADDITIONAL_EVIDENCE_AVAILABLE">Additional Evidence Available</option>
                      <option value="FALSE_POSITIVE_SUSPECTED">Suspected Model False Positive</option>
                      <option value="BUSINESS_CONTEXT">Merchant Business Context</option>
                      <option value="OTHER">Other Reviewer Discretion</option>
                    </select>
                  </div>
                )}

                <div>
                  <label className="block text-[11px] font-semibold text-[#5A7168] uppercase mb-1">
                    Decision Notes
                  </label>
                  <textarea
                    rows={2}
                    placeholder="Add operational reviewer notes..."
                    value={decisionReason}
                    onChange={(e) => setDecisionReason(e.target.value)}
                    disabled={!isAnalystOrHigher}
                    className="w-full p-2.5 bg-[#F8FBFA] border border-[#D4E3DC] rounded-xl text-xs text-[#0F2922] focus:outline-none focus:border-[#0D5C43]"
                  />
                </div>

                {!isAnalystOrHigher && (
                  <div className="p-2.5 rounded-xl bg-[#F4F8F6] border border-[#E2ECE7] text-xs text-[#5A7168] flex items-center gap-2">
                    <Lock className="w-3.5 h-3.5 text-amber-600" />
                    <span>Read-only role cannot record decisions or outcomes.</span>
                  </div>
                )}

                {confirmingDecision ? (
                  <div className="p-3 rounded-xl bg-amber-50 border border-amber-300 space-y-2">
                    <p className="text-xs font-semibold text-amber-900">
                      Confirm recording &quot;{selectedDecision}&quot;{isOverride ? ' (AI Override)' : ''}?
                    </p>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={executeRecordDecision}
                        disabled={submittingDecision}
                        className="flex-1 py-2 rounded-xl bg-[#0D5C43] hover:bg-[#0A4A36] text-white text-xs font-semibold cursor-pointer"
                      >
                        {submittingDecision ? 'Saving...' : 'Confirm & Save'}
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmingDecision(false)}
                        className="px-3 py-2 rounded-xl bg-white border border-[#D4E3DC] text-xs font-semibold text-[#0F2922] cursor-pointer"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={handleRequestDecisionSubmit}
                    disabled={submittingDecision || !isAnalystOrHigher}
                    className="w-full py-2.5 rounded-xl bg-[#0D5C43] hover:bg-[#0A4A36] disabled:opacity-50 text-white text-xs font-semibold transition flex items-center justify-center gap-2 cursor-pointer"
                  >
                    {submittingDecision ? <Loader2 className="w-4 h-4 animate-spin" /> : <UserCheck className="w-4 h-4" />}
                    <span>Record Human Decision</span>
                  </button>
                )}

                <div className="pt-3 border-t border-[#EEF4F1] space-y-1.5">
                  <label className="block text-[11px] font-semibold text-[#5A7168] uppercase">
                    Final Outcome Verdict
                  </label>
                  <div className="flex gap-2">
                    <select
                      value={selectedOutcome}
                      onChange={(e) => setSelectedOutcome(e.target.value)}
                      disabled={!isAnalystOrHigher}
                      className="flex-1 p-2 bg-[#F8FBFA] border border-[#D4E3DC] rounded-xl text-xs text-[#0F2922] disabled:opacity-50"
                    >
                      <option value="PENDING">PENDING</option>
                      <option value="VERIFIED_LEGITIMATE">VERIFIED LEGITIMATE</option>
                      <option value="CONFIRMED_RISK">CONFIRMED RISK</option>
                      <option value="INSUFFICIENT_EVIDENCE">INSUFFICIENT EVIDENCE</option>
                    </select>
                    <button
                      type="button"
                      onClick={handleRecordOutcome}
                      disabled={submittingOutcome || !isAnalystOrHigher}
                      className="px-3.5 py-2 rounded-xl bg-[#0F2922] hover:bg-[#0A3B2C] disabled:opacity-50 text-white text-xs font-semibold cursor-pointer"
                    >
                      {submittingOutcome ? '...' : 'Save Verdict'}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Audit Trail & Embedded Copilot */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* Audit Trail */}
            <div className="bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm space-y-4">
              <div className="flex items-center justify-between border-b border-[#EEF4F1] pb-3">
                <h3 className="text-sm font-bold text-[#0F2922] flex items-center gap-2">
                  <History className="w-4 h-4 text-[#0D5C43]" /> Investigation History &amp; Audit Trail
                </h3>
                <span className="text-[11px] text-[#5A7168]">Append-only ledger</span>
              </div>

              {auditTrail.length === 0 ? (
                <p className="text-xs text-[#5A7168] py-4 text-center">No audit events recorded yet.</p>
              ) : (
                <div className="relative pl-5 space-y-4 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-[#E2ECE7]">
                  {auditTrail.map((ev, idx) => (
                    <div key={idx} className="relative">
                      <div
                        className={`absolute -left-5 top-1 w-3 h-3 rounded-full border-2 bg-white ${
                          ev.actor_type === 'HUMAN'
                            ? 'border-[#0D5C43]'
                            : ev.actor_type === 'AI'
                            ? 'border-blue-500'
                            : 'border-slate-400'
                        }`}
                      />
                      <div className="flex items-center justify-between gap-2 flex-wrap">
                        <span className="text-xs font-mono font-bold text-[#0F2922]">{ev.event_type}</span>
                        <span className="text-[11px] text-[#5A7168] font-mono">
                          {new Date(ev.event_timestamp).toLocaleTimeString()}
                        </span>
                      </div>
                      <p className="text-xs text-[#5A7168] mt-0.5">{ev.description}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Embedded RISOLVE Copilot */}
            <div className="bg-white border border-[#E2ECE7] rounded-2xl p-5 shadow-sm flex flex-col justify-between space-y-4">
              <div>
                <div className="flex items-center justify-between border-b border-[#EEF4F1] pb-3 mb-3">
                  <h3 className="text-sm font-bold text-[#0F2922] flex items-center gap-2">
                    <Sparkles className="w-4 h-4 text-[#0D5C43]" /> RISOLVE Copilot
                  </h3>
                  <span className="text-[11px] px-2 py-0.5 rounded-full bg-emerald-50 text-[#0D5C43] font-semibold">
                    Evidence-Grounded
                  </span>
                </div>

                <div className="flex flex-wrap gap-1.5 mb-3">
                  {[
                    'Why was this flagged?',
                    'What evidence suggests this could be legitimate?',
                    'What evidence is missing?',
                    'Summarize this case',
                  ].map((q) => (
                    <button
                      key={q}
                      type="button"
                      onClick={() => handleAskCopilot(q)}
                      disabled={copilotLoading}
                      className="px-2.5 py-1 rounded-lg bg-[#F4F8F6] hover:bg-[#E7F1EC] border border-[#E2ECE7] text-[11px] font-medium text-[#0F2922] cursor-pointer transition"
                    >
                      {q}
                    </button>
                  ))}
                </div>

                {copilotError && (
                  <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700 mb-3">
                    {copilotError}
                  </div>
                )}

                {copilotLoading ? (
                  <div className="p-6 rounded-xl bg-[#F8FBFA] border border-[#E2ECE7] text-center text-xs text-[#5A7168] flex items-center justify-center gap-2">
                    <Loader2 className="w-4 h-4 animate-spin text-[#0D5C43]" /> Synthesizing grounded answer...
                  </div>
                ) : copilotResponse ? (
                  <div className="p-4 rounded-xl bg-[#F8FBFA] border border-[#E2ECE7] space-y-2.5 text-xs">
                    <div className="flex items-center justify-between text-[11px] font-semibold text-[#0D5C43] border-b border-[#E2ECE7] pb-1.5">
                      <span>&quot;{lastAskedQuestion || copilotQuestion}&quot;</span>
                      <span>{copilotResponse.grounding_status}</span>
                    </div>
                    <p className="text-[#0F2922] leading-relaxed">{copilotResponse.answer}</p>
                    {copilotResponse.cited_evidence?.length > 0 && (
                      <div className="flex flex-wrap gap-1 pt-1">
                        {copilotResponse.cited_evidence.map((c, i) => (
                          <span key={i} className="px-2 py-0.5 rounded bg-white border border-[#D4E3DC] font-mono text-[10px]">
                            {c}
                          </span>
                        ))}
                      </div>
                    )}
                    <p className="text-[10px] text-[#5A7168] italic">{copilotResponse.disclaimer}</p>
                  </div>
                ) : (
                  <div className="p-6 rounded-xl bg-[#F8FBFA] border border-[#E2ECE7] text-center text-xs text-[#5A7168]">
                    Select a prompt above or ask a question about this transaction.
                  </div>
                )}
              </div>

              <div className="flex gap-2 pt-2 border-t border-[#EEF4F1]">
                <input
                  type="text"
                  placeholder="Ask anything about this transaction..."
                  value={copilotQuestion}
                  onChange={(e) => setCopilotQuestion(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleAskCopilot()}
                  className="flex-1 px-3 py-2 bg-[#F8FBFA] border border-[#D4E3DC] rounded-xl text-xs text-[#0F2922] focus:outline-none focus:border-[#0D5C43]"
                />
                <button
                  type="button"
                  onClick={() => handleAskCopilot()}
                  disabled={copilotLoading || !copilotQuestion.trim()}
                  className="px-4 py-2 rounded-xl bg-[#0D5C43] hover:bg-[#0A4A36] disabled:opacity-50 text-white text-xs font-semibold cursor-pointer inline-flex items-center gap-1.5"
                >
                  <Send className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
