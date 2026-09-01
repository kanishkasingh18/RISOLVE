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
  askCopilot
} from '../api/api';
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
  Zap
} from 'lucide-react';

import { UserRole, hasRole } from '../api/auth';
import { useRealtime } from '../realtime/RealtimeContext';

export default function InvestigationPanel({ transactionId, currentUser, onClose }) {
  const isAnalystOrHigher = hasRole(currentUser?.role, UserRole.RISK_ANALYST);
  const { lastEvent } = useRealtime();
  const [caseData, setCaseData] = useState(null);
  const [investigation, setInvestigation] = useState(null);
  const [reasoning, setReasoning] = useState(null);
  const [resolution, setResolution] = useState(null);
  const [auditTrail, setAuditTrail] = useState([]);
  
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  const [draftCopied, setDraftCopied] = useState(false);
  const [draftContent, setDraftContent] = useState("");
  
  const [investigatingStep, setInvestigatingStep] = useState(0);

  // Human Decision States
  const [selectedDecision, setSelectedDecision] = useState("MANUAL_REVIEW");
  const [decisionReason, setDecisionReason] = useState("");
  const [overrideReason, setOverrideReason] = useState("");
  const [submittingDecision, setSubmittingDecision] = useState(false);
  const [decisionError, setDecisionError] = useState(null);

  // Outcome States
  const [selectedOutcome, setSelectedOutcome] = useState("PENDING");
  const [submittingOutcome, setSubmittingOutcome] = useState(false);

  // Copilot States
  const [copilotQuestion, setCopilotQuestion] = useState("");
  const [copilotResponse, setCopilotResponse] = useState(null);
  const [copilotLoading, setCopilotLoading] = useState(false);

  const refreshAuditTrail = useCallback(async () => {
    try {
      const trail = await fetchAuditTrail(transactionId);
      setAuditTrail(trail);
    } catch (e) {
      console.warn("Failed to fetch audit trail:", e);
    }
  }, [transactionId]);

  useEffect(() => {
    if (!lastEvent || !transactionId) return;
    if (lastEvent.transaction_id === transactionId) {
      refreshAuditTrail();
      fetchCase(transactionId).then(setCaseData).catch(() => {});
    }
  }, [lastEvent, transactionId, refreshAuditTrail]);


  const handleAskCopilot = async (qString) => {
    const query = qString || copilotQuestion;
    if (!query || !query.trim()) return;
    setCopilotLoading(true);
    try {
      const res = await askCopilot(transactionId, query.trim());
      setCopilotResponse(res);
      setCopilotQuestion(query.trim());
      refreshAuditTrail();
    } catch (err) {
      alert("Copilot query failed: " + err.message);
    } finally {
      setCopilotLoading(false);
    }
  };

  useEffect(() => {
    async function loadData() {
      setLoading(true);
      setError(null);
      setInvestigatingStep(0);
      try {
        const c = await fetchCase(transactionId);
        setCaseData(c);
        if (c.human_decision) setSelectedDecision(c.human_decision);
        if (c.decision_reason) setDecisionReason(c.decision_reason);
        if (c.override_reason) setOverrideReason(c.override_reason);
        if (c.final_outcome) setSelectedOutcome(c.final_outcome);

        if (c.status === 'REVIEW_READY' || c.status === 'REVIEWED') {
          const inv = await fetchInvestigation(transactionId);
          setInvestigation(inv);
          const reas = await fetchReasoning(transactionId);
          setReasoning(reas);
          const res = await fetchResolution(transactionId);
          setResolution(res);
          try {
            await fetchCaseIntelligence(transactionId);
          } catch (e) {
            console.warn("Case intelligence not available:", e);
          }
          setDraftContent(res.draft_response);
          refreshAuditTrail();
        }
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    if (transactionId) loadData();
  }, [transactionId, refreshAuditTrail]);

  const handleInvestigate = async () => {
    try {
      setCaseData({ ...caseData, status: 'INVESTIGATING' });
      setInvestigatingStep(1);
      
      setTimeout(() => setInvestigatingStep(2), 500);
      setTimeout(() => setInvestigatingStep(3), 1000);
      setTimeout(() => setInvestigatingStep(4), 1500);
      
      const res = await investigateCase(transactionId);
      setTimeout(async () => {
        setCaseData(res.case);
        const inv = await fetchInvestigation(transactionId);
        setInvestigation(inv);
        const reas = await fetchReasoning(transactionId);
        setReasoning(reas);
        const resPlan = await fetchResolution(transactionId);
        setResolution(resPlan);
        setDraftContent(resPlan.draft_response);
        refreshAuditTrail();
        setInvestigatingStep(0);
      }, 2000);
    } catch (err) {
      setError(err.message);
      setInvestigatingStep(0);
    }
  };

  const handleRecordDecision = async () => {
    setSubmittingDecision(true);
    setDecisionError(null);
    try {
      const isOverride = reasoning && selectedDecision !== reasoning.recommended_next_step;
      if (isOverride && !overrideReason) {
        setDecisionError("Override reason is mandatory when human decision differs from AI recommendation.");
        setSubmittingDecision(false);
        return;
      }

      const res = await recordHumanDecision(transactionId, {
        human_decision: selectedDecision,
        decision_reason: decisionReason,
        override_reason: isOverride ? overrideReason : null,
        reviewer_id: "Demo Reviewer",
      });
      setCaseData(res.case);
      refreshAuditTrail();
    } catch (err) {
      setDecisionError(err.message);
    } finally {
      setSubmittingDecision(false);
    }
  };

  const handleRecordOutcome = async () => {
    setSubmittingOutcome(true);
    try {
      const res = await recordFinalOutcome(transactionId, selectedOutcome);
      setCaseData(res.case);
      refreshAuditTrail();
    } catch (err) {
      alert("Failed to submit outcome: " + err.message);
    } finally {
      setSubmittingOutcome(false);
    }
  };

  const handleCopyDraft = () => {
    navigator.clipboard.writeText(draftContent);
    setDraftCopied(true);
    setTimeout(() => setDraftCopied(false), 2000);
  };

  const isHeroCase = transactionId === 'DEMO-RS-004';

  if (loading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-12 text-slate-400">
        <Loader2 className="w-8 h-8 animate-spin text-indigo-500 mb-3" />
        <p className="text-xs font-mono text-slate-300">Retrieving transaction case context...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex-1 p-8 bg-slate-950">
        <button onClick={onClose} className="lg:hidden flex items-center gap-1 text-slate-400 text-xs mb-4">
          <ChevronLeft className="w-4 h-4" /> Back to Queue
        </button>
        <div className="p-6 bg-rose-500/10 border border-rose-500/20 rounded-2xl text-rose-300">
          <div className="flex items-center gap-2 font-bold mb-2 text-rose-400">
            <AlertCircle className="w-5 h-5" /> Failed to Load Case Context
          </div>
          <p className="text-xs">{error}</p>
        </div>
      </div>
    );
  }

  const mlProb = investigation ? (investigation.risk_assessment.risk_probability * 100).toFixed(0) : null;
  const isConflict = investigation && investigation.conflicting_evidence;

  return (
    <div className="flex-1 flex flex-col bg-slate-950 text-slate-100 overflow-y-auto">
      {/* Top Mobile Bar & Case Banner */}
      <div className="bg-slate-900/90 border-b border-slate-800 p-4 sticky top-0 z-20 backdrop-blur-md flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button 
            onClick={onClose} 
            className="lg:hidden p-1.5 bg-slate-800 hover:bg-slate-700 rounded-lg text-slate-300 transition-colors"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-base font-extrabold text-white font-mono">{transactionId}</h2>
              {isHeroCase && (
                <span className="px-2 py-0.5 bg-amber-500/20 text-amber-300 border border-amber-500/30 rounded text-[10px] font-bold uppercase tracking-wider flex items-center gap-1">
                  <Sparkles className="w-3 h-3 text-amber-400" /> Hero Demonstration Case
                </span>
              )}
              <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold tracking-wider uppercase border ${
                caseData?.status === 'REVIEWED' ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' :
                caseData?.status === 'REVIEW_READY' ? 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20' :
                caseData?.status === 'INVESTIGATING' ? 'bg-purple-500/10 text-purple-400 border-purple-500/20 animate-pulse' :
                'bg-slate-800 text-slate-400 border-slate-700'
              }`}>
                {caseData?.status?.replace('_', ' ')}
              </span>
            </div>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Risk Investigation Workbench &bull; Transaction ID: <span className="font-mono text-slate-300">{transactionId}</span>
            </p>
          </div>
        </div>

        {/* Action Button: Start Investigation if NEW */}
        {caseData?.status === 'NEW' && (
          <button
            onClick={handleInvestigate}
            disabled={investigatingStep > 0}
            className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 active:bg-indigo-700 disabled:opacity-50 text-white font-bold text-xs rounded-xl shadow-lg shadow-indigo-600/30 transition-all flex items-center gap-2 cursor-pointer"
          >
            {investigatingStep > 0 ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Running Investigation Pipeline...</span>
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

      {/* Investigation Progress Loading Steps Overlay */}
      {investigatingStep > 0 && (
        <div className="p-6 bg-slate-900/90 border-b border-slate-800 space-y-3">
          <p className="text-xs font-mono text-indigo-400 font-bold uppercase tracking-wider flex items-center gap-2">
            <Loader2 className="w-3.5 h-3.5 animate-spin" /> Risk Investigation Pipeline Execution
          </p>
          <div className="grid grid-cols-5 gap-2 text-[10px] font-mono">
            <div className={`p-2 rounded-lg border ${investigatingStep >= 1 ? 'bg-indigo-500/20 text-indigo-300 border-indigo-500/40' : 'bg-slate-950 text-slate-600 border-slate-800'}`}>
              1. Tx Retrieved ✓
            </div>
            <div className={`p-2 rounded-lg border ${investigatingStep >= 2 ? 'bg-indigo-500/20 text-indigo-300 border-indigo-500/40' : 'bg-slate-950 text-slate-600 border-slate-800'}`}>
              2. ML Risk Scoring ✓
            </div>
            <div className={`p-2 rounded-lg border ${investigatingStep >= 3 ? 'bg-indigo-500/20 text-indigo-300 border-indigo-500/40' : 'bg-slate-950 text-slate-600 border-slate-800'}`}>
              3. Evidence Engine ✓
            </div>
            <div className={`p-2 rounded-lg border ${investigatingStep >= 4 ? 'bg-indigo-500/20 text-indigo-300 border-indigo-500/40' : 'bg-slate-950 text-slate-600 border-slate-800'}`}>
              4. AI Reasoning ✓
            </div>
            <div className={`p-2 rounded-lg border ${investigatingStep >= 5 ? 'bg-indigo-500/20 text-indigo-300 border-indigo-500/40' : 'bg-slate-950 text-slate-600 border-slate-800'}`}>
              5. Resolution Plan ✓
            </div>
          </div>
        </div>
      )}

      {/* Main Workspace Body */}
      <div className="p-5 lg:p-6 space-y-6">
        
        {/* State 1: Uninvestigated Case State */}
        {caseData?.status === 'NEW' && (
          <div className="p-8 bg-slate-900/60 border border-slate-800 rounded-2xl text-center space-y-3 max-w-xl mx-auto my-8">
            <div className="w-12 h-12 rounded-2xl bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 flex items-center justify-center mx-auto">
              <Zap className="w-6 h-6" />
            </div>
            <h3 className="text-base font-bold text-white">Investigation Not Started</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              This transaction has raw ML telemetry but context evidence and AI reasoning have not yet been evaluated. Click below to launch the risk investigation sequence.
            </p>
            <button
              onClick={handleInvestigate}
              className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white font-bold text-xs rounded-xl shadow-lg shadow-indigo-600/30 transition-all inline-flex items-center gap-2 cursor-pointer mt-2"
            >
              <Zap className="w-4 h-4" /> Trigger Risk Investigation
            </button>
          </div>
        )}

        {/* State 2: Ready / Reviewed Case View */}
        {(caseData?.status === 'REVIEW_READY' || caseData?.status === 'REVIEWED') && (
          <>
            {/* HERO CASE / TOP SCORING CARD & CONFLICT BANNER */}
            <div className="space-y-4">
              
              {/* Conflicting Evidence Alert Banner */}
              {isConflict && (
                <div className="p-4 bg-gradient-to-r from-amber-500/15 via-amber-500/10 to-transparent border border-amber-500/30 rounded-2xl flex items-start gap-3 shadow-lg shadow-amber-500/5 glow-conflict">
                  <div className="p-2 bg-amber-500/20 text-amber-400 rounded-xl shrink-0">
                    <Scale className="w-5 h-5" />
                  </div>
                  <div className="flex-1">
                    <div className="flex items-center justify-between">
                      <h4 className="text-xs font-extrabold text-amber-300 uppercase tracking-wider font-mono">
                        CONFLICTING EVIDENCE DETECTED
                      </h4>
                      <span className="text-[10px] px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 font-mono font-bold">
                        HIGH CONTEXT CONFLICT
                      </span>
                    </div>
                    <p className="text-xs text-slate-300 mt-1 leading-relaxed">
                      ML model flags high risk telemetry ({mlProb}%), but customer profile exhibits long-term trust context and zero chargeback history. Human review is recommended to balance model signals with trust context.
                    </p>
                  </div>
                </div>
              )}

              {/* Top ML Score & Key Metrics Banner */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                {/* Score Card */}
                <div className="bg-slate-900/90 border border-slate-800 p-4 rounded-2xl flex flex-col justify-between">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-extrabold uppercase tracking-wider text-slate-400 font-mono">
                      ML RISK PROBABILITY
                    </span>
                    <span className="text-[10px] px-2 py-0.5 rounded-md bg-slate-800 text-slate-300 font-mono">
                      RandomForest
                    </span>
                  </div>
                  <div className="my-2 flex items-baseline gap-2">
                    <span className={`text-3xl font-black font-mono ${
                      Number(mlProb) >= 70 ? 'text-rose-400' : Number(mlProb) >= 40 ? 'text-amber-400' : 'text-emerald-400'
                    }`}>
                      {mlProb}%
                    </span>
                    <span className="text-xs font-semibold text-slate-400">Risk Score</span>
                  </div>
                  <p className="text-[10px] text-slate-500 leading-tight">
                    Model-generated risk probability, not a fraud verdict.
                  </p>
                </div>

                {/* Evidence Summary Card */}
                <div className="bg-slate-900/90 border border-slate-800 p-4 rounded-2xl flex flex-col justify-between">
                  <span className="text-[10px] font-extrabold uppercase tracking-wider text-slate-400 font-mono">
                    EVIDENCE COUNTS
                  </span>
                  <div className="my-2 grid grid-cols-2 gap-2">
                    <div className="p-2 bg-rose-500/10 border border-rose-500/20 rounded-xl">
                      <span className="text-[10px] text-rose-400 block font-semibold">Risk Signals</span>
                      <span className="text-lg font-bold text-rose-300 font-mono">{investigation?.risk_evidence?.length || 0}</span>
                    </div>
                    <div className="p-2 bg-emerald-500/10 border border-emerald-500/20 rounded-xl">
                      <span className="text-[10px] text-emerald-400 block font-semibold">Trust Signals</span>
                      <span className="text-lg font-bold text-emerald-300 font-mono">{investigation?.trust_evidence?.length || 0}</span>
                    </div>
                  </div>
                  <span className="text-[10px] text-slate-500 font-mono">
                    Evidence Conflict: {isConflict ? 'YES (Active)' : 'NO'}
                  </span>
                </div>

                {/* AI Next Step Card */}
                <div className="bg-slate-900/90 border border-slate-800 p-4 rounded-2xl flex flex-col justify-between">
                  <span className="text-[10px] font-extrabold uppercase tracking-wider text-indigo-400 font-mono flex items-center gap-1">
                    <Bot className="w-3.5 h-3.5" /> AI RECOMMENDATION
                  </span>
                  <div className="my-2">
                    <span className={`inline-block px-3 py-1 rounded-xl text-xs font-extrabold uppercase tracking-wider font-mono ${
                      reasoning?.recommended_next_step === 'ALLOW' ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30' :
                      reasoning?.recommended_next_step === 'BLOCK' ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' :
                      'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30'
                    }`}>
                      {reasoning?.recommended_next_step?.replace('_', ' ') || 'MANUAL REVIEW'}
                    </span>
                  </div>
                  <p className="text-[10px] text-slate-500">
                    Advisory recommendation generated by Risk Reasoning engine.
                  </p>
                </div>

                {/* Human Decision / Outcome Status */}
                <div className="bg-slate-900/90 border border-slate-800 p-4 rounded-2xl flex flex-col justify-between">
                  <span className="text-[10px] font-extrabold uppercase tracking-wider text-slate-400 font-mono flex items-center gap-1">
                    <UserCheck className="w-3.5 h-3.5" /> DECISION STATUS
                  </span>
                  <div className="my-2">
                    <span className={`inline-block px-3 py-1 rounded-xl text-xs font-extrabold uppercase tracking-wider font-mono ${
                      caseData?.human_decision ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30' : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                    }`}>
                      {caseData?.human_decision ? `DECIDED: ${caseData.human_decision}` : 'PENDING HUMAN REVIEW'}
                    </span>
                  </div>
                  <p className="text-[10px] text-slate-500 font-mono">
                    Final Outcome: {caseData?.final_outcome || 'PENDING'}
                  </p>
                </div>
              </div>
            </div>

            {/* PART 11 — RISK VS TRUST EVIDENCE PRESENTATION */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              
              {/* Risk Evidence Cards Container */}
              <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 space-y-4">
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <div className="flex items-center gap-2">
                    <div className="p-1.5 bg-rose-500/10 text-rose-400 rounded-lg">
                      <ShieldAlert className="w-4 h-4" />
                    </div>
                    <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
                      RISK EVIDENCE SIGNALS ({investigation?.risk_evidence?.length || 0})
                    </h3>
                  </div>
                  <span className="text-[10px] text-rose-400 font-mono font-bold">MODEL CONCERNS</span>
                </div>

                <div className="space-y-3">
                  {investigation?.risk_evidence?.map((item, idx) => (
                    <div key={idx} className="p-3.5 bg-slate-950/80 border border-rose-500/20 rounded-xl hover:border-rose-500/40 transition-colors">
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="font-mono text-xs font-bold text-rose-300 capitalize">{item.type?.replace(/_/g, ' ')}</span>
                        <span className={`text-[9px] px-2 py-0.5 rounded font-extrabold uppercase font-mono ${
                          item.severity === 'high' ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                        }`}>
                          SEVERITY: {item.severity?.toUpperCase() || 'HIGH'}
                        </span>
                      </div>
                      <p className="text-xs text-slate-300 leading-relaxed mb-2">{item.description}</p>
                      <div className="text-[10px] font-mono text-slate-500 bg-slate-900 p-1.5 rounded flex items-center justify-between">
                        <span>Observed Value:</span>
                        <span className="text-slate-300 font-semibold">{item.value ?? 'Flagged'}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Trust Evidence Cards Container */}
              <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 space-y-4">
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <div className="flex items-center gap-2">
                    <div className="p-1.5 bg-emerald-500/10 text-emerald-400 rounded-lg">
                      <ShieldCheck className="w-4 h-4" />
                    </div>
                    <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
                      CONTEXTUAL TRUST SIGNALS ({investigation?.trust_evidence?.length || 0})
                    </h3>
                  </div>
                  <span className="text-[10px] text-emerald-400 font-mono font-bold">CUSTOMER REPUTATION</span>
                </div>

                <div className="space-y-3">
                  {investigation?.trust_evidence?.map((item, idx) => (
                    <div key={idx} className="p-3.5 bg-slate-950/80 border border-emerald-500/20 rounded-xl hover:border-emerald-500/40 transition-colors">
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="font-mono text-xs font-bold text-emerald-300 capitalize">{item.type?.replace(/_/g, ' ')}</span>
                        <span className="text-[9px] px-2 py-0.5 rounded font-extrabold uppercase font-mono bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                          SEVERITY: {item.severity?.toUpperCase() || 'HIGH'}
                        </span>
                      </div>
                      <p className="text-xs text-slate-300 leading-relaxed mb-2">{item.description}</p>
                      <div className="text-[10px] font-mono text-slate-500 bg-slate-900 p-1.5 rounded flex items-center justify-between">
                        <span>Observed Value:</span>
                        <span className="text-slate-300 font-semibold">{item.value ?? 'Verified'}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* PART 13 — AI RISK REASONING SECTION */}
            <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 space-y-4">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div className="flex items-center gap-2">
                  <div className="p-1.5 bg-indigo-500/10 text-indigo-400 rounded-lg">
                    <Bot className="w-4 h-4" />
                  </div>
                  <div>
                    <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
                      AI RISK ASSESSMENT &amp; REASONING
                    </h3>
                    <p className="text-[10px] text-slate-400">Contextual evaluation combining ML telemetry and historical trust</p>
                  </div>
                </div>
                <span className="px-2.5 py-1 bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 rounded-lg text-[10px] font-mono font-bold uppercase">
                  Advisory Assessment
                </span>
              </div>

              <div className="space-y-4">
                {/* Core Assessment Paragraph */}
                <div className="p-4 bg-slate-950/90 border border-indigo-500/20 rounded-xl space-y-2">
                  <span className="text-[10px] font-mono font-bold text-indigo-400 uppercase tracking-wider">
                    EVALUATION SUMMARY
                  </span>
                  <p className="text-xs text-slate-200 leading-relaxed font-sans">
                    {reasoning?.ai_assessment || "Multiple behavioral signals increase model risk score, but strong customer trust tenure creates conflicting evidence."}
                  </p>
                </div>

                {/* Analytical Points Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-4 bg-slate-950/70 border border-slate-800 rounded-xl space-y-2">
                    <span className="text-[10px] font-mono font-bold text-amber-400 uppercase tracking-wider flex items-center gap-1">
                      <Scale className="w-3 h-3" /> CONFLICT ANALYSIS
                    </span>
                    <p className="text-xs text-slate-300 leading-relaxed">
                      {reasoning?.reasoning_summary || "High transaction amount vs historical average triggers model alert, but customer has 300+ days tenure without disputes."}
                    </p>
                  </div>

                  <div className="p-4 bg-slate-950/70 border border-slate-800 rounded-xl space-y-2">
                    <span className="text-[10px] font-mono font-bold text-indigo-400 uppercase tracking-wider flex items-center gap-1">
                      <HelpCircle className="w-3 h-3" /> MISSING INFORMATION &amp; VERIFICATION
                    </span>
                    <ul className="text-xs text-slate-300 space-y-1 list-disc list-inside">
                      {reasoning?.missing_information?.map((info, idx) => (
                        <li key={idx}>{info}</li>
                      )) || (
                        <li>Out-of-band customer confirmation of transaction intent.</li>
                      )}
                    </ul>
                  </div>
                </div>
              </div>
            </div>

            {/* PART 14 & 15 — RESOLUTION CENTER & HUMAN DECISION SECTION */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
              
              {/* Left 2 Cols: Resolution Center & Draft Response */}
              <div className="lg:col-span-2 bg-slate-900/90 border border-slate-800 rounded-2xl p-5 space-y-4">
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <div className="flex items-center gap-2">
                    <div className="p-1.5 bg-blue-500/10 text-blue-400 rounded-lg">
                      <FileText className="w-4 h-4" />
                    </div>
                    <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
                      RESOLUTION CENTER &amp; REVIEWER DRAFT
                    </h3>
                  </div>
                  <button
                    onClick={handleCopyDraft}
                    className="px-3 py-1.5 bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-300 border border-indigo-500/30 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-colors cursor-pointer"
                  >
                    {draftCopied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <ClipboardCopy className="w-3.5 h-3.5" />}
                    <span>{draftCopied ? 'Draft Copied!' : 'Copy Draft'}</span>
                  </button>
                </div>

                <div className="space-y-3">
                  <div className="p-3 bg-slate-950 border border-slate-800 rounded-xl grid grid-cols-3 text-xs font-mono gap-3">
                    <div>
                      <span className="text-[10px] text-slate-500 block">PRIORITY</span>
                      <span className={`font-bold ${
                        resolution?.priority === 'CRITICAL' ? 'text-rose-400' :
                        resolution?.priority === 'HIGH' ? 'text-amber-400' :
                        resolution?.priority === 'MEDIUM' ? 'text-indigo-400' :
                        'text-emerald-400'
                      }`}>{resolution?.priority || 'MEDIUM'}</span>
                    </div>
                    <div>
                      <span className="text-[10px] text-slate-500 block">COMPLETENESS</span>
                      <span className="text-indigo-400 font-bold">{resolution?.evidence_completeness || 'N/A'}</span>
                    </div>
                    <div>
                      <span className="text-[10px] text-slate-500 block">RECOMMENDED</span>
                      <span className="text-purple-400 font-bold text-[10px]">{resolution?.recommended_next_step?.replace('_',' ') || 'REVIEW'}</span>
                    </div>
                  </div>

                  {resolution?.missing_information?.length > 0 && (
                    <div className="p-3 bg-amber-500/5 border border-amber-500/20 rounded-xl">
                      <span className="text-[10px] font-mono font-bold text-amber-400 uppercase tracking-wider block mb-2">MISSING EVIDENCE</span>
                      <ul className="space-y-1">
                        {resolution.missing_information.map((item, i) => (
                          <li key={i} className="flex items-start gap-2 text-xs text-slate-300">
                            <span className="text-amber-400 mt-0.5">⚠</span>
                            <span className="font-mono">{item.replace(/_/g, ' ')}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  
                  <div>
                    <label className="block text-[10px] font-mono font-bold text-slate-400 uppercase tracking-wider mb-1.5">
                      REVIEWER DRAFT RESPONSE (EDITABLE)
                    </label>
                    <textarea
                      rows={5}
                      className="w-full p-3.5 bg-slate-950 border border-slate-800 rounded-xl text-xs font-mono text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500 leading-relaxed"
                      value={draftContent}
                      onChange={(e) => setDraftContent(e.target.value)}
                    />
                  </div>
                </div>
              </div>

              {/* Right Col: Human Decision Operational Control Panel */}
              <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 space-y-4">
                <div className="flex items-center gap-2 border-b border-slate-800 pb-3">
                  <div className="p-1.5 bg-emerald-500/10 text-emerald-400 rounded-lg">
                    <UserCheck className="w-4 h-4" />
                  </div>
                  <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
                    HUMAN DECISION CONTROL
                  </h3>
                </div>

                {decisionError && (
                  <div className="p-3 bg-rose-500/10 border border-rose-500/20 rounded-xl text-xs text-rose-300">
                    {decisionError}
                  </div>
                )}

                <div className="space-y-3">
                  <div>
                    <label className="block text-[10px] font-mono font-bold text-slate-400 uppercase tracking-wider mb-1.5">
                      SELECT HUMAN DECISION
                    </label>
                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                      {[
                        { id: 'ALLOW', label: 'ALLOW', color: 'emerald' },
                        { id: 'REQUEST_VERIFICATION', label: 'REQ VERIFY', color: 'indigo' },
                        { id: 'MANUAL_REVIEW', label: 'MANUAL REVIEW', color: 'indigo' },
                        { id: 'HOLD_FOR_EVIDENCE', label: 'HOLD EVIDENCE', color: 'amber' },
                        { id: 'ESCALATE', label: 'ESCALATE', color: 'purple' },
                        { id: 'CONFIRM_RISK', label: 'CONFIRM RISK', color: 'rose' },
                      ].map((item) => (
                        <button
                          key={item.id}
                          type="button"
                          onClick={() => setSelectedDecision(item.id)}
                          className={`py-2 px-1.5 rounded-xl text-[10px] font-mono font-extrabold border transition-all cursor-pointer text-center truncate ${
                            selectedDecision === item.id
                              ? item.color === 'emerald' ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500'
                              : item.color === 'rose' ? 'bg-rose-500/20 text-rose-300 border-rose-500'
                              : item.color === 'amber' ? 'bg-amber-500/20 text-amber-300 border-amber-500'
                              : item.color === 'purple' ? 'bg-purple-500/20 text-purple-300 border-purple-500'
                              : 'bg-indigo-500/20 text-indigo-300 border-indigo-500'
                              : 'bg-slate-950 text-slate-400 border-slate-800 hover:border-slate-700'
                          }`}
                        >
                          {item.label}
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* Mandated Override Reason if human decision differs from AI recommendation */}
                  {reasoning && selectedDecision !== reasoning.recommended_next_step && (
                    <div className="p-3 bg-amber-500/10 border border-amber-500/20 rounded-xl space-y-2">
                      <label className="block text-[10px] font-mono font-bold text-amber-300 uppercase tracking-wider">
                        MANDATORY OVERRIDE REASON
                      </label>
                      <select
                        value={overrideReason}
                        onChange={(e) => setOverrideReason(e.target.value)}
                        className="w-full p-2 bg-slate-950 border border-amber-500/30 rounded-lg text-xs font-mono text-slate-200"
                      >
                        <option value="">-- Select Override Justification --</option>
                        <option value="STRONG_TRUST_EVIDENCE">Strong Trust Tenure Context</option>
                        <option value="VERIFIED_OUT_OF_BAND">Verified via Out-of-band Phone</option>
                        <option value="KNOWN_VIP_CUSTOMER">Known VIP Account Relationship</option>
                        <option value="MODEL_FALSE_POSITIVE">Suspected Model Anomaly False Positive</option>
                        <option value="OTHER_REVIEWER_DISCRETION">Other Reviewer Operational Discretion</option>
                      </select>
                    </div>
                  )}

                  <div>
                    <label className="block text-[10px] font-mono font-bold text-slate-400 uppercase tracking-wider mb-1">
                      DECISION REASON / NOTES
                    </label>
                    <textarea
                      rows={2}
                      placeholder="Add operational reviewer notes..."
                      className="w-full p-2.5 bg-slate-950 border border-slate-800 rounded-xl text-xs font-mono text-slate-200 focus:outline-none"
                      value={decisionReason}
                      onChange={(e) => setDecisionReason(e.target.value)}
                    />
                  </div>

                  {!isAnalystOrHigher && (
                    <div className="p-2.5 bg-slate-950 border border-slate-800 rounded-xl text-[11px] font-mono text-slate-400 flex items-center gap-2">
                      <span className="text-amber-400">🔒</span>
                      <span>READ-ONLY ROLE: Account cannot record human decisions or outcomes.</span>
                    </div>
                  )}

                  <button
                    onClick={handleRecordDecision}
                    disabled={submittingDecision || !isAnalystOrHigher}
                    className={`w-full py-2.5 font-bold text-xs rounded-xl shadow-lg transition-all flex items-center justify-center gap-2 ${
                      !isAnalystOrHigher
                        ? 'bg-slate-800 text-slate-500 cursor-not-allowed border border-slate-700'
                        : 'bg-emerald-600 hover:bg-emerald-500 active:bg-emerald-700 text-white cursor-pointer shadow-emerald-600/30'
                    }`}
                  >
                    {submittingDecision ? <Loader2 className="w-4 h-4 animate-spin" /> : <UserCheck className="w-4 h-4" />}
                    <span>Record Human Decision</span>
                  </button>

                  {/* Final Outcome Selector */}
                  <div className="pt-3 border-t border-slate-800 space-y-2">
                    <label className="block text-[10px] font-mono font-bold text-slate-400 uppercase tracking-wider">
                      FINAL OUTCOME VERDICT
                    </label>
                    <div className="flex gap-2">
                      <select
                        value={selectedOutcome}
                        onChange={(e) => setSelectedOutcome(e.target.value)}
                        disabled={!isAnalystOrHigher}
                        className="flex-1 p-2 bg-slate-950 border border-slate-800 rounded-xl text-xs font-mono text-slate-200 disabled:opacity-50"
                      >
                        <option value="PENDING">PENDING</option>
                        <option value="VERIFIED_LEGITIMATE">VERIFIED LEGITIMATE</option>
                        <option value="CONFIRMED_RISK">CONFIRMED RISK</option>
                        <option value="INSUFFICIENT_EVIDENCE">INSUFFICIENT EVIDENCE</option>
                      </select>
                      <button
                        onClick={handleRecordOutcome}
                        disabled={submittingOutcome || !isAnalystOrHigher}
                        className={`px-3 py-2 font-bold text-xs rounded-xl transition-all ${
                          !isAnalystOrHigher
                            ? 'bg-slate-800 text-slate-500 cursor-not-allowed'
                            : 'bg-indigo-600 hover:bg-indigo-500 text-white cursor-pointer'
                        }`}
                      >
                        {submittingOutcome ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : 'Save Verdict'}
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* PART 16 & PART 17 — AUDIT TRAIL & COPILOT SIDE-BY-SIDE */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              
              {/* PART 16 — VERTICAL AUDIT TRAIL */}
              <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 space-y-4">
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <div className="flex items-center gap-2">
                    <div className="p-1.5 bg-slate-800 text-slate-300 rounded-lg">
                      <History className="w-4 h-4" />
                    </div>
                    <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
                      APPEND-ONLY AUDIT TRAIL TIMELINE
                    </h3>
                  </div>
                  <span className="text-[10px] font-mono text-slate-500">Immutable Ledger</span>
                </div>

                <div className="relative pl-6 space-y-4 before:absolute before:left-2.5 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-800">
                  {auditTrail.length === 0 ? (
                    <div className="text-xs text-slate-500 py-4 font-mono">No audit trail entries recorded yet.</div>
                  ) : (
                    auditTrail.map((ev, idx) => (
                      <div key={idx} className="relative group">
                        <div className={`absolute -left-6 top-0.5 w-3.5 h-3.5 rounded-full border-2 bg-slate-950 ${
                          ev.actor_type === 'HUMAN' ? 'border-emerald-400' : ev.actor_type === 'AI' ? 'border-indigo-400' : 'border-slate-500'
                        }`} />
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="text-xs font-mono font-bold text-slate-200">{ev.event_type}</span>
                            <span className={`text-[9px] px-1.5 py-0.2 rounded font-mono font-bold uppercase ${
                              ev.actor_type === 'HUMAN' ? 'bg-emerald-500/10 text-emerald-400' :
                              ev.actor_type === 'AI' ? 'bg-indigo-500/10 text-indigo-400' : 'bg-slate-800 text-slate-400'
                            }`}>
                              {ev.actor_type}
                            </span>
                            <span className="text-[10px] font-mono text-slate-500 ml-auto">
                              {new Date(ev.event_timestamp).toLocaleTimeString()}
                            </span>
                          </div>
                          <p className="text-xs text-slate-400 mt-1">{ev.description}</p>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* PART 17 — RISOLVE COPILOT EMBEDDED ASSISTANT */}
              <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 space-y-4 flex flex-col justify-between">
                <div>
                  <div className="flex items-center justify-between border-b border-slate-800 pb-3 mb-4">
                    <div className="flex items-center gap-2">
                      <div className="p-1.5 bg-indigo-500/10 text-indigo-400 rounded-lg">
                        <Sparkles className="w-4 h-4 text-indigo-400" />
                      </div>
                      <div>
                        <h3 className="text-xs font-extrabold text-white uppercase tracking-wider font-mono">
                          RISOLVE COPILOT
                        </h3>
                        <p className="text-[10px] text-slate-400">Ask grounded questions about this investigation</p>
                      </div>
                    </div>
                    <span className="text-[9px] px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-300 font-mono">
                      Grounded AI
                    </span>
                  </div>

                  {/* Quick Action Prompt Pills */}
                  <div className="flex flex-wrap gap-1.5 mb-4">
                    {[
                      "Why was this flagged?",
                      "Explain conflicting evidence",
                      "What evidence is missing?",
                      "Summarize this case",
                      "What should I verify?"
                    ].map((q, idx) => (
                      <button
                        key={idx}
                        onClick={() => handleAskCopilot(q)}
                        disabled={copilotLoading}
                        className="px-2.5 py-1 bg-slate-950 hover:bg-indigo-500/10 border border-slate-800 hover:border-indigo-500/30 text-slate-300 hover:text-indigo-300 rounded-lg text-[11px] font-mono transition-all text-left cursor-pointer"
                      >
                        {q}
                      </button>
                    ))}
                  </div>

                  {/* Copilot Response Card */}
                  {copilotLoading ? (
                    <div className="p-6 bg-slate-950 border border-slate-800 rounded-xl text-center text-slate-400 text-xs font-mono flex items-center justify-center gap-2">
                      <Loader2 className="w-4 h-4 animate-spin text-indigo-400" /> Synthesizing grounded copilot answer...
                    </div>
                  ) : copilotResponse ? (
                    <div className="p-4 bg-slate-950 border border-indigo-500/20 rounded-xl space-y-3">
                      <div className="flex items-center justify-between text-[10px] font-mono text-indigo-400 font-bold border-b border-slate-900 pb-2">
                        <span>QUESTION: &quot;{copilotResponse.question}&quot;</span>
                      </div>
                      <p className="text-xs text-slate-200 leading-relaxed">{copilotResponse.answer}</p>
                      
                      {copilotResponse.cited_evidence?.length > 0 && (
                        <div className="pt-2 border-t border-slate-900">
                          <span className="text-[10px] font-mono font-bold text-slate-400 uppercase">CITED EVIDENCE:</span>
                          <ul className="text-[11px] text-slate-300 list-disc list-inside space-y-0.5 mt-1 font-mono">
                            {copilotResponse.cited_evidence.map((cit, i) => (
                              <li key={i}>{cit}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="p-6 bg-slate-950/60 border border-slate-800/80 rounded-xl text-center text-slate-500 text-xs font-mono">
                      Select a quick prompt above or type a custom question below to consult Copilot.
                    </div>
                  )}
                </div>

                {/* Question Input Box */}
                <div className="pt-3 border-t border-slate-800 flex gap-2">
                  <input
                    type="text"
                    placeholder="Ask Copilot about this case..."
                    className="flex-1 p-2.5 bg-slate-950 border border-slate-800 rounded-xl text-xs font-mono text-slate-200 focus:outline-none focus:border-indigo-500"
                    value={copilotQuestion}
                    onChange={(e) => setCopilotQuestion(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleAskCopilot()}
                  />
                  <button
                    onClick={() => handleAskCopilot()}
                    disabled={copilotLoading || !copilotQuestion.trim()}
                    className="px-4 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-bold text-xs rounded-xl shadow-md cursor-pointer transition-all flex items-center justify-center"
                  >
                    <Send className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
