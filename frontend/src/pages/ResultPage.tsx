import { useNavigate } from 'react-router-dom';
import { Activity, AlertTriangle, CheckCircle, ArrowLeft, RefreshCw, FileText } from 'lucide-react';
import { motion } from 'framer-motion';
import type { ReactNode } from 'react';
import { useAppContext } from '../context/AppContext';

// Lightweight markdown renderer that handles the syntax produced by the backend.
// Supports: ### headings, **bold**, *italic*, and "- " list items.
const renderInline = (text: string): ReactNode[] => {
  const parts: ReactNode[] = [];
  // Split by **bold** and *italic* while preserving the delimiters
  const regex = /(\*\*[^*]+\*\*|\*[^*]+\*)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let key = 0;
  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith('**')) {
      parts.push(<strong key={key++} className="font-bold text-gray-900">{token.slice(2, -2)}</strong>);
    } else if (token.startsWith('*')) {
      parts.push(<em key={key++} className="italic">{token.slice(1, -1)}</em>);
    }
    lastIndex = regex.lastIndex;
  }
  if (lastIndex < text.length) parts.push(text.slice(lastIndex));
  return parts;
};

const renderMarkdown = (md: string): ReactNode[] => {
  const lines = md.split('\n');
  const elements: ReactNode[] = [];
  let listItems: string[] = [];

  const flushList = () => {
    if (listItems.length > 0) {
      elements.push(
        <ul key={`ul-${elements.length}`} className="list-disc list-inside space-y-1 my-2 text-gray-700">
          {listItems.map((item, i) => (
            <li key={i}>{renderInline(item)}</li>
          ))}
        </ul>
      );
      listItems = [];
    }
  };

  lines.forEach((line, idx) => {
    const trimmed = line.trim();
    if (!trimmed) {
      flushList();
      return;
    }
    if (trimmed.startsWith('### ')) {
      flushList();
      elements.push(
        <h3 key={idx} className="text-xl font-bold text-gray-900 mb-3 mt-4 text-center">{renderInline(trimmed.slice(4))}</h3>
      );
    } else if (trimmed.startsWith('## ')) {
      flushList();
      elements.push(
        <h2 key={idx} className="text-lg font-bold text-gray-900 mb-2">{renderInline(trimmed.slice(3))}</h2>
      );
    } else if (trimmed.startsWith('# ')) {
      flushList();
      elements.push(
        <h1 key={idx} className="text-2xl font-bold text-gray-900 mb-2">{renderInline(trimmed.slice(2))}</h1>
      );
    } else if (trimmed.startsWith('- ')) {
      listItems.push(trimmed.slice(2));
    } else {
      flushList();
      elements.push(
        <p key={idx} className="text-gray-700 leading-relaxed my-2">{renderInline(trimmed)}</p>
      );
    }
  });
  flushList();
  return elements;
};

const ResultPage = () => {
  const navigate = useNavigate();
  const { result, drugs } = useAppContext();

  if (!result) {
    return (
      <div className="text-center py-20">
        <p className="text-gray-500 mb-4">No results found.</p>
        <button onClick={() => navigate('/')} className="text-blue-600 font-bold">Back to Home</button>
      </div>
    );
  }

  const hasInteraction = result.interactions && result.interactions.length > 0;
  const isHighRisk = result.severity === 'High';
  const isModerate = result.severity === 'Moderate';
  const bannerStyle = isHighRisk
    ? 'bg-red-50 border-red-200'
    : isModerate
    ? 'bg-amber-50 border-amber-200'
    : hasInteraction
    ? 'bg-yellow-50 border-yellow-200'
    : 'bg-green-50 border-green-200';
  const iconStyle = isHighRisk
    ? 'bg-red-100 text-red-600'
    : isModerate
    ? 'bg-amber-100 text-amber-600'
    : hasInteraction
    ? 'bg-yellow-100 text-yellow-600'
    : 'bg-green-100 text-green-600';
  const titleStyle = isHighRisk
    ? 'text-red-900'
    : isModerate
    ? 'text-amber-900'
    : hasInteraction
    ? 'text-yellow-900'
    : 'text-green-900';
  const descStyle = isHighRisk
    ? 'text-red-700'
    : isModerate
    ? 'text-amber-700'
    : hasInteraction
    ? 'text-yellow-700'
    : 'text-green-700';

  // Build every drug pair and match against detected interactions.
  // Pairs with no interaction are shown as "Safe".
  const allPairs = (() => {
    const pairs: any[] = [];
    const list = drugs.map(d => d.name);
    for (let i = 0; i < list.length; i++) {
      for (let j = i + 1; j < list.length; j++) {
        const a = list[i];
        const b = list[j];
        const match = (result.interactions || []).find((inter: any) =>
          (inter.drug_a === a && inter.drug_b === b) ||
          (inter.drug_a === b && inter.drug_b === a)
        );
        if (match) {
          pairs.push(match);
        } else {
          pairs.push({
            drug_a: a,
            drug_b: b,
            severity: 'Safe',
            type: 'No known interaction',
            probability: 0,
          });
        }
      }
    }
    return pairs;
  })();

  return (
    <div className="max-w-3xl mx-auto px-4 py-8">
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        className="space-y-6"
      >
        <div className="flex justify-between items-center mb-2">
          <button onClick={() => navigate('/patient')} className="flex items-center text-gray-500 hover:text-blue-600 transition">
            <ArrowLeft className="w-4 h-4 mr-1" /> Back to Patient Details
          </button>
          <span className="text-sm font-bold text-gray-400">Analysis ID: #{Math.floor(Math.random() * 10000)}</span>
        </div>

        {/* Risk Banner */}
        <div className={`rounded-3xl p-8 border-2 flex items-center gap-6 ${bannerStyle}`}>
          <div className={`w-20 h-20 rounded-full flex items-center justify-center shrink-0 ${iconStyle}`}>
            {hasInteraction ? <AlertTriangle className="w-10 h-10" /> : <CheckCircle className="w-10 h-10" />}
          </div>
          <div>
            <h2 className={`text-2xl font-bold mb-1 ${titleStyle}`}>
              {hasInteraction ? 'Interaction Detected' : 'Safe to Use Together'}
            </h2>
            <p className={`text-sm ${descStyle}`}>
              {hasInteraction
                ? `${result.severity} severity level identified with ${(result.confidence * 100).toFixed(1)}% confidence.`
                : 'No significant interactions found between the drugs analyzed.'}
            </p>
          </div>
        </div>

        {/* Detailed Explanation */}
        <div className="bg-white rounded-3xl shadow-xl p-8 border border-gray-100">
          <h3 className="text-lg font-bold text-gray-900 mb-6 flex items-center">
            <FileText className="mr-2 text-blue-600" /> Clinical Explanation
          </h3>
          <div className="bg-gray-50 rounded-2xl p-6 border border-gray-100">
            {renderMarkdown(result.explanation)}
          </div>
          
          <div className="mt-8 grid grid-cols-2 gap-4">
            <div className="bg-blue-50 rounded-2xl p-4">
              <span className="block text-xs font-bold text-blue-900 mb-1 uppercase tracking-wider">Analyzed Drugs</span>
              <p className="text-sm text-blue-700 font-medium">{drugs.map(d => d.name).join(', ')}</p>
            </div>
            <div className="bg-purple-50 rounded-2xl p-4">
              <span className="block text-xs font-bold text-purple-900 mb-1 uppercase tracking-wider">AI Confidence</span>
              <p className="text-sm text-purple-700 font-medium">{(result.confidence * 100).toFixed(2)}% Accuracy</p>
            </div>
          </div>

          {allPairs.length > 0 && (
            <div className="mt-8">
              <h4 className="text-sm font-bold text-gray-900 mb-4 flex items-center">
                <Activity className="mr-2 text-blue-600 w-5 h-5" /> Detected Interaction Pairs
              </h4>
              <div className="space-y-3">
                {allPairs.map((inter: any, idx: number) => {
                  const sevColor = inter.severity === 'High' ? 'border-red-200 bg-red-50' : inter.severity === 'Moderate' ? 'border-amber-200 bg-amber-50' : inter.severity === 'Safe' ? 'border-green-200 bg-green-50' : 'border-yellow-200 bg-yellow-50';
                  const sevText = inter.severity === 'High' ? 'text-red-700' : inter.severity === 'Moderate' ? 'text-amber-700' : inter.severity === 'Safe' ? 'text-green-700' : 'text-yellow-700';
                  return (
                    <div key={idx} className={`rounded-2xl border p-4 ${sevColor}`}>
                      <div className="flex justify-between items-start">
                        <div>
                          <p className="font-bold text-gray-900">{inter.drug_a} <span className="text-gray-400">+</span> {inter.drug_b}</p>
                          <p className="text-xs text-gray-500 mt-1">{inter.type}</p>
                        </div>
                        <div className="text-right">
                          <span className={`text-xs font-bold uppercase tracking-wide ${sevText}`}>{inter.severity}</span>
                          <p className="text-xs text-gray-500 mt-1">{inter.probability ? (inter.probability * 100).toFixed(1) + '%' : ''}</p>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        <button
          onClick={() => navigate('/input')}
          className="w-full bg-blue-600 text-white py-4 rounded-2xl font-bold hover:bg-blue-700 transition flex items-center justify-center gap-2 shadow-lg shadow-blue-100"
        >
          <RefreshCw className="w-5 h-5" /> Start New Analysis
        </button>
      </motion.div>
    </div>
  );
};

export default ResultPage;
