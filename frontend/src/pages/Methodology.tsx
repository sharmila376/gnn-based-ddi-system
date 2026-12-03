import { useMemo, useRef, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Share2, Cpu, Database, Info } from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import ForceGraph2D from 'react-force-graph-2d';

const Methodology = () => {
  const { drugs, result, patientInfo } = useAppContext();
  const fgRef = useRef<any>(null);

  const hasInteraction = !!(result?.interactions && result.interactions.length > 0);
  const patientAge = parseInt(patientInfo?.age || '0', 10);
  const conditions = (patientInfo?.conditions || '').toLowerCase();
  const patientHighRisk = patientAge > 65 || conditions.includes('liver') || conditions.includes('kidney');

  const finalAction = (() => {
    if (hasInteraction && patientHighRisk) {
      return {
        bg: 'bg-slate-900',
        badge: 'bg-red-500 animate-pulse',
        label: result?.severity === 'High' ? 'Critical' : result?.severity || 'High Severity',
        desc: 'Severity escalated due to interaction + high-risk patient profile.',
      };
    }
    if (hasInteraction) {
      const sev = result?.severity || 'Moderate';
      return {
        bg: 'bg-slate-900',
        badge: sev === 'High' ? 'bg-red-500' : sev === 'Moderate' ? 'bg-amber-500' : 'bg-yellow-500',
        label: sev === 'High' ? 'High Severity' : sev === 'Moderate' ? 'Moderate' : 'Low',
        desc: 'Interaction detected; monitor and consult physician based on severity.',
      };
    }
    return {
      bg: 'bg-emerald-900',
      badge: 'bg-emerald-500',
      label: 'Safe',
      desc: 'No significant interactions; standard monitoring recommended.',
    };
  })();

  // Graph data preparation
  const graphData = useMemo(() => {
    if (result?.graph_data) return result.graph_data;
    
    // Default/Empty state
    return {
      nodes: drugs.map(d => ({ id: d.name, name: d.name, val: 5 })),
      links: []
    };
  }, [result, drugs]);

  // Configure d3 force simulation: push connected nodes apart and repel all nodes.
  useEffect(() => {
    const fg = fgRef.current;
    if (!fg) return;
    const linkForce = fg.d3Force('link');
    if (linkForce && typeof linkForce.distance === 'function') {
      linkForce.distance(180);
    }
    const chargeForce = fg.d3Force('charge');
    if (chargeForce && typeof chargeForce.strength === 'function') {
      chargeForce.strength(-300);
    }
    fg.d3ReheatSimulation();
    // After the simulation settles, zoom/center so all nodes are visible.
    setTimeout(() => {
      try { fg.zoomToFit(400, 80); } catch (e) { /* noop */ }
    }, 800);
  }, [graphData]);

  return (
    <div className="max-w-6xl mx-auto px-6 py-12">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="space-y-12"
      >
        <div className="text-center space-y-4">
          <h1 className="text-5xl font-black text-slate-900 tracking-tight">
            Technical <span className="text-blue-600">Methodology</span>
          </h1>
          <p className="text-lg text-slate-500 max-w-2xl mx-auto leading-relaxed">
            Deep dive into the Graph Neural Network architecture and molecular processing engine.
          </p>
        </div>

        {/* Drug Structures Section */}
        <section className="bg-white rounded-[2rem] shadow-xl shadow-slate-200/50 p-10 border border-slate-100">
          <div className="flex items-center justify-between mb-8">
            <h2 className="text-2xl font-bold text-slate-900 flex items-center">
              <Cpu className="mr-3 text-blue-500 w-8 h-8" /> Molecular Fingerprinting
            </h2>
            <div className="flex items-center text-xs font-bold text-slate-400 uppercase tracking-widest bg-slate-50 px-4 py-2 rounded-full border border-slate-100">
              <Info className="w-3 h-3 mr-2" /> RDKit Rendering Engine
            </div>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {drugs.length > 0 ? (
              drugs.map((drug, idx) => (
                <motion.div 
                  key={idx}
                  whileHover={{ y: -5 }}
                  className="bg-slate-50/50 rounded-3xl p-6 border border-slate-100 hover:border-blue-200 hover:bg-white transition-all duration-300"
                >
                  <div className="flex items-center justify-between mb-4">
                    <span className="text-xs font-black text-blue-600 bg-blue-50 px-3 py-1 rounded-lg uppercase">Drug {idx + 1}</span>
                    <h3 className="font-bold text-slate-800 text-lg">{drug.name}</h3>
                  </div>
                  
                  <div 
                    className="bg-white rounded-2xl p-4 mb-6 shadow-sm border border-slate-100 flex justify-center items-center min-h-[220px] overflow-hidden"
                  >
                    {drug.svg ? (
                      <div 
                        className="w-full h-full flex items-center justify-center"
                        dangerouslySetInnerHTML={{ __html: drug.svg }} 
                      />
                    ) : (
                      <div className="text-slate-300 flex flex-col items-center">
                        <Database className="w-12 h-12 mb-2 opacity-20" />
                        <span className="text-[10px] font-bold uppercase tracking-widest">Structure Unavailable</span>
                      </div>
                    )}
                  </div>
                  
                  <div className="space-y-2">
                    <span className="text-[10px] font-bold text-slate-400 uppercase tracking-tighter">SMILES Notation</span>
                    <code className="text-[11px] bg-slate-100 px-3 py-2 rounded-xl text-slate-600 block truncate font-mono border border-slate-200">
                      {drug.smiles}
                    </code>
                  </div>
                </motion.div>
              ))
            ) : (
              <div className="col-span-full py-20 text-center text-slate-400 bg-slate-50/50 rounded-3xl border-2 border-dashed border-slate-200">
                <PillIcon className="w-12 h-12 mx-auto mb-4 opacity-20" />
                <p className="font-medium">No medications identified yet.<br/><span className="text-sm font-normal opacity-70">Start an analysis to view molecular graphs.</span></p>
              </div>
            )}
          </div>
        </section>

        {/* Interaction Graph Section */}
        <section className="bg-slate-900 rounded-[2.5rem] shadow-2xl p-1 p-md-10 text-white overflow-hidden relative border-4 border-slate-800">
          <div className="relative z-10 p-8 md:p-10">
            <div className="flex flex-col md:flex-row md:items-end justify-between mb-8 gap-4">
              <div>
                <h2 className="text-3xl font-black mb-3 flex items-center">
                  <Share2 className="mr-3 text-blue-400 w-10 h-10" /> Interaction Network
                </h2>
                <p className="text-slate-400 max-w-xl leading-relaxed">
                  Real-time visualization of the drug-drug interaction space. Red connections indicate high-risk pathways identified by our GNN model.
                </p>
              </div>
              <div className="flex gap-3">
                 <div className="flex items-center text-[10px] font-bold bg-white/5 border border-white/10 px-4 py-2 rounded-xl">
                    <div className="w-2 h-2 rounded-full bg-blue-400 mr-2" /> Drug Node
                 </div>
                 <div className="flex items-center text-[10px] font-bold bg-white/5 border border-white/10 px-4 py-2 rounded-xl">
                    <div className="w-2 h-2 rounded-full bg-red-500 mr-2" /> Toxic Link
                 </div>
              </div>
            </div>

            <div className="bg-black/40 rounded-3xl border border-white/5 overflow-hidden backdrop-blur-xl">
              <ForceGraph2D
                ref={fgRef}
                graphData={graphData}
                height={400}
                backgroundColor="rgba(0,0,0,0)"
                nodeColor={() => "#60a5fa"}
                nodeLabel="name"
                nodeCanvasObjectMode={() => 'after'}
                nodeCanvasObject={(node: any, ctx, globalScale) => {
                  const label = node.name || node.id;
                  const fontSize = 12 / globalScale;
                  ctx.font = `bold ${fontSize}px Sans-Serif`;
                  ctx.textAlign = 'center';
                  ctx.textBaseline = 'middle';
                  ctx.fillStyle = '#e2e8f0';
                  ctx.fillText(label, node.x, node.y - (node.val || 5) - 10);
                }}
                linkColor={(link: any) => link.color || '#ffffff22'}
                linkWidth={(link: any) => (link.width || 2) + 1}
                linkLabel={(link: any) => `${link.severity || ''}${link.type ? ' — ' + link.type : ''}`}
                linkCanvasObjectMode={() => 'after'}
                linkCanvasObject={(link: any, ctx, globalScale) => {
                  if (!link.type && !link.severity) return;
                  const source = link.source as any;
                  const target = link.target as any;
                  if (typeof source === 'string' || typeof target === 'string') return;
                  const midX = (source.x + target.x) / 2;
                  const midY = (source.y + target.y) / 2;
                  const fontSize = 11 / globalScale;
                  ctx.font = `bold ${fontSize}px Sans-Serif`;
                  ctx.textAlign = 'center';
                  ctx.textBaseline = 'middle';
                  const label = `${link.severity || ''}${link.type ? ' • ' + link.type : ''}`;
                  const metrics = ctx.measureText(label);
                  const padX = 6 / globalScale;
                  const padY = 4 / globalScale;
                  ctx.fillStyle = 'rgba(15, 23, 42, 0.9)';
                  ctx.fillRect(midX - metrics.width / 2 - padX, midY - fontSize / 2 - padY, metrics.width + padX * 2, fontSize + padY * 2);
                  ctx.fillStyle = link.color || '#f87171';
                  ctx.fillText(label, midX, midY);
                }}
                linkDirectionalParticles={(link: any) => (link.severity === 'High' ? 4 : link.severity === 'Moderate' ? 2 : 1)}
                linkDirectionalParticleWidth={3}
                linkDirectionalParticleColor={(link: any) => link.color || '#f87171'}
                nodeRelSize={5}
                cooldownTicks={150}
                d3AlphaDecay={0.02}
                d3VelocityDecay={0.3}
                autoPauseRedraw={false}
                enableNodeDrag={true}
              />
            </div>
          </div>
          {/* Decorative background effects */}
          <div className="absolute top-0 right-0 w-[500px] h-[500px] bg-blue-600/20 rounded-full -mr-64 -mt-64 blur-[120px]" />
          <div className="absolute bottom-0 left-0 w-[400px] h-[400px] bg-purple-600/10 rounded-full -ml-48 -mb-48 blur-[100px]" />
        </section>

        {/* Analysis Pipeline */}
        <section className="bg-white rounded-[2rem] p-10 border border-slate-100 shadow-xl shadow-slate-200/40">
          <h2 className="text-2xl font-bold text-slate-900 mb-8 flex items-center">
            <Cpu className="mr-3 text-blue-500 w-8 h-8" /> System Processing Pipeline
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 relative">
            {[
              { title: 'Identification', desc: 'OCR & RxNorm standardize brand names to drug IDs.', icon: SearchIcon },
              { title: 'Molecular GNN', desc: 'RDKit builds atom/bond graphs; GCN encodes each drug structure.', icon: BeakerIcon },
              { title: 'R-GCN Inference', desc: 'Relational GCN over the DDI graph predicts interaction links and severity (Minor/Moderate/Major) trained on DDInter 2.0 labels.', icon: Cpu },
              { title: 'Clinical Logic', desc: 'Patient-specific factors adjust final risk and explanation.', icon: ShieldCheck }
            ].map((step, i) => (
              <div key={i} className="relative z-10 bg-slate-50 rounded-2xl p-6 border border-slate-100">
                <div className="w-10 h-10 bg-white rounded-xl shadow-sm flex items-center justify-center mb-4 text-blue-600">
                  <step.icon className="w-6 h-6" />
                </div>
                <h3 className="font-bold text-slate-800 mb-2">{step.title}</h3>
                <p className="text-xs text-slate-500 leading-relaxed">{step.desc}</p>
              </div>
            ))}
            {/* Connector Line for Desktop */}
            <div className="hidden md:block absolute top-1/2 left-0 w-full h-0.5 bg-slate-200 -translate-y-1/2 z-0" />
          </div>
        </section>

        {/* Clinical Severity Matrix */}
        <section className="bg-white rounded-[2rem] p-10 border border-slate-100 shadow-xl shadow-slate-200/40">
          <div className="flex flex-col md:flex-row gap-10">
            <div className="md:w-1/3">
              <h2 className="text-2xl font-bold text-slate-900 mb-4 flex items-center">
                <ShieldCheck className="mr-3 text-emerald-500 w-8 h-8" /> Decision Matrix
              </h2>
              <p className="text-sm text-slate-500 leading-relaxed">
                How our AI merges GNN predictions with patient-specific medical context to provide actionable clinical advice.
              </p>
            </div>
            <div className="md:w-2/3 grid grid-cols-2 gap-4">
              <div className={`p-6 rounded-2xl border ${hasInteraction ? 'bg-red-50 border-red-100' : 'bg-emerald-50 border-emerald-100'}`}>
                <h4 className={`font-bold text-sm mb-2 ${hasInteraction ? 'text-red-700' : 'text-emerald-700'}`}>
                  GNN Result: {hasInteraction ? 'Interaction Detected' : 'No Interaction'}
                </h4>
                <p className={`text-[11px] leading-tight ${hasInteraction ? 'text-red-600' : 'text-emerald-600'}`}>
                  {hasInteraction
                    ? 'Detected potential metabolic pathway interference or competitive binding.'
                    : 'No significant interaction pathways identified between the analyzed drugs.'}
                </p>
              </div>
              <div className={`p-6 rounded-2xl border ${patientHighRisk ? 'bg-blue-50 border-blue-100' : 'bg-slate-50 border-slate-100'}`}>
                <h4 className={`font-bold text-sm mb-2 ${patientHighRisk ? 'text-blue-700' : 'text-slate-700'}`}>
                  Patient: {patientHighRisk ? 'High Risk' : 'Standard Risk'}
                </h4>
                <p className={`text-[11px] leading-tight ${patientHighRisk ? 'text-blue-600' : 'text-slate-500'}`}>
                  {patientHighRisk
                    ? 'Elderly age (>65) or pre-existing organ conditions (Liver/Kidney).'
                    : 'No elevated risk factors identified from patient profile.'}
                </p>
              </div>
              <div className={`col-span-2 p-6 rounded-2xl flex items-center justify-between ${finalAction.bg}`}>
                <div>
                  <h4 className="text-white font-bold text-sm mb-1">Final Clinical Action</h4>
                  <p className="text-slate-400 text-[11px]">{finalAction.desc}</p>
                </div>
                <div className={`${finalAction.badge} text-white text-[10px] font-black px-4 py-2 rounded-lg uppercase tracking-widest`}>
                  {finalAction.label}
                </div>
              </div>
            </div>
          </div>
        </section>
      </motion.div>
    </div>
  );
};

const SearchIcon = ({ className }: { className?: string }) => (
  <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
  </svg>
);

const BeakerIcon = ({ className }: { className?: string }) => (
  <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.641.32a2 2 0 01-1.287.172l-2.083-.417a2 2 0 00-1.022.547l-2.388 2.388a2 2 0 000 2.828l2.388 2.388a2 2 0 002.828 0l2.388-2.388a2 2 0 00.547-1.022l.417-2.083a2 2 0 00-.172-1.287l-.32-.641a6 6 0 00-.517-3.86l.477-2.387a2 2 0 00-.547-1.022l-2.388-2.388a2 2 0 00-2.828 0l-2.388 2.388a2 2 0 000 2.828l2.388 2.388a2 2 0 002.828 0l2.388-2.388z" />
  </svg>
);

const ShieldCheck = ({ className }: { className?: string }) => (
  <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
  </svg>
);

const PillIcon = ({ className }: { className?: string }) => (
  <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M9 9l5 5m-5 5l10-10a4.95 4.95 0 10-7-7L2 12a4.95 4.95 0 007 7z" />
  </svg>
);

export default Methodology;
