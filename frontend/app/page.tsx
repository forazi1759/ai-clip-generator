'use client';

import React, { useState } from 'react';
import {
  Upload,
  Sparkles,
  Flame,
  Play,
  Download,
  RotateCcw,
  CheckCircle2,
  Loader2,
  Type,
  ChevronDown,
  Layers,
  Camera,
  X,
  Copy,
  Check,
  Archive,
  Share2,
  Maximize2
} from 'lucide-react';

function YoutubeIcon({ className = "w-4 h-4" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="currentColor">
      <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/>
    </svg>
  );
}

interface Clip {
  id: string;
  clip_id: string;
  base_clip_id?: string;
  session_id?: string;
  title: string;
  start_time: string;
  end_time: string;
  duration: string;
  virality_score: number;
  hook: string;
  reason: string;
  caption?: string;
  hashtags?: string;
  layout: string;
  aspect_ratio?: string;
  video_url: string;
  thumbnail_url: string;
  style: string;
}

export default function OpenShortsStudio() {
  const [activeTab, setActiveTab] = useState<'url' | 'upload'>('url');
  const [url, setUrl] = useState('');
  const [file, setFile] = useState<File | null>(null);

  // Customization States - Default: 9:16 Instagram Reels
  const [numClips, setNumClips] = useState('10 Clips');
  const [duration, setDuration] = useState('30-40s (Standard Viral)');
  const [language, setLanguage] = useState('English');
  const [focusMode, setFocusMode] = useState('auto');
  const [aspectRatio, setAspectRatio] = useState('9:16');

  // Loading & Pipeline Tracker
  const [loading, setLoading] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [stepMessage, setStepMessage] = useState('');
  const [clips, setClips] = useState<Clip[]>([]);
  const [currentSessionId, setCurrentSessionId] = useState<string>('');
  const [error, setError] = useState<string | null>(null);

  // Video Modal & Restyle State
  const [selectedClip, setSelectedClip] = useState<Clip | null>(null);
  const [selectedStyle, setSelectedStyle] = useState('mrbeast');
  const [restyling, setRestyling] = useState(false);
  const [copiedText, setCopiedText] = useState(false);

  const stylePresets = [
    { id: 'mrbeast', label: 'MrBeast Viral', color: 'bg-yellow-400 text-black', desc: 'Yellow bold impact with auto emojis' },
    { id: 'hormozi', label: 'Hormozi Neon', color: 'bg-green-400 text-black', desc: 'Neon green punchy word-by-word' },
    { id: 'cyber', label: 'Cyberpunk Glow', color: 'bg-fuchsia-500 text-white', desc: 'Cyan & Pink high-tech active pop' },
    { id: 'minimal', label: 'Clean Minimal', color: 'bg-white text-black', desc: 'Clean elegant white subtle caption' },
  ];

  const handleGenerateUrl = async () => {
    if (!url.trim()) {
      setError('অনুগ্রহ করে একটি সঠিক ইউটিউব লিঙ্ক দিন।');
      return;
    }
    setError(null);
    setLoading(true);
    setCurrentStep(1);
    setStepMessage('ভিডিও ডাউনলোড ও ১৬kHz অডিও প্রসেস করা হচ্ছে...');

    const timer2 = setTimeout(() => {
      setCurrentStep(2);
      setStepMessage('Faster-Whisper দিয়ে প্রতিটি ডায়ালগ ট্রান্সক্রিপ্ট করা হচ্ছে...');
    }, 4000);

    const timer3 = setTimeout(() => {
      setCurrentStep(3);
      setStepMessage('Gemini AI দিয়ে বিষয়ভিত্তিক ক্যাপশন ও হ্যাশট্যাগ তৈরি হচ্ছে...');
    }, 8000);

    const timer4 = setTimeout(() => {
      setCurrentStep(4);
      setStepMessage(`${aspectRatio} Instagram Reels রেশিওতে ভিডিও ফ্রেম ও সাবটাইটেল তৈরি হচ্ছে...`);
    }, 12000);

    try {
      const res = await fetch('http://localhost:8000/api/process-url', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          url,
          num_clips: numClips,
          duration,
          language,
          focus_mode: focusMode,
          aspect_ratio: aspectRatio
        }),
      });

      clearTimeout(timer2);
      clearTimeout(timer3);
      clearTimeout(timer4);

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || 'সার্ভার প্রসেসিং এ ত্রুটি হয়েছে।');
      }

      const data = await res.json();
      setCurrentStep(5);
      setStepMessage('Instagram Reels (৯:১৬ HD) ভিডিও সফলভাবে প্রস্তুত!');
      setClips(data.clips || []);
      if (data.session_id) setCurrentSessionId(data.session_id);
      else if (data.clips && data.clips[0]?.session_id) setCurrentSessionId(data.clips[0].session_id);
    } catch (err: any) {
      setError(err.message || 'ভিডিও তৈরিতে সমস্যা হয়েছে। আবার চেষ্টা করুন।');
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateUpload = async () => {
    if (!file) {
      setError('অনুগ্রহ করে একটি ভিডিও ফাইল আপলোড করুন।');
      return;
    }
    setError(null);
    setLoading(true);
    setCurrentStep(1);
    setStepMessage('ভিডিও আপলোড ও ১৬kHz অডিও প্রসেস করা হচ্ছে...');

    const timer2 = setTimeout(() => {
      setCurrentStep(2);
      setStepMessage('Faster-Whisper দিয়ে প্রতিটি ডায়ালগ ট্রান্সক্রিপ্ট করা হচ্ছে...');
    }, 3000);

    const timer3 = setTimeout(() => {
      setCurrentStep(3);
      setStepMessage('Gemini AI দিয়ে বিষয়ভিত্তিক ক্যাপশন ও হ্যাশট্যাগ তৈরি হচ্ছে...');
    }, 6000);

    const timer4 = setTimeout(() => {
      setCurrentStep(4);
      setStepMessage(`${aspectRatio} Instagram Reels রেশিওতে ভিডিও ফ্রেম ও সাবটাইটেল তৈরি হচ্ছে...`);
    }, 9000);

    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('num_clips', numClips);
      formData.append('duration', duration);
      formData.append('language', language);
      formData.append('focus_mode', focusMode);
      formData.append('aspect_ratio', aspectRatio);

      const res = await fetch('http://localhost:8000/api/process-upload', {
        method: 'POST',
        body: formData,
      });

      clearTimeout(timer2);
      clearTimeout(timer3);
      clearTimeout(timer4);

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || 'আপলোড প্রসেসিং ব্যর্থ হয়েছে।');
      }

      const data = await res.json();
      setCurrentStep(5);
      setStepMessage('Instagram Reels (৯:১৬ HD) ভিডিও সফলভাবে প্রস্তুত!');
      setClips(data.clips || []);
      if (data.session_id) setCurrentSessionId(data.session_id);
      else if (data.clips && data.clips[0]?.session_id) setCurrentSessionId(data.clips[0].session_id);
    } catch (err: any) {
      setError(err.message || 'ভিডিও তৈরিতে সমস্যা হয়েছে।');
    } finally {
      setLoading(false);
    }
  };

  const handleApplyStyle = async (newStyle: string) => {
    if (!selectedClip || restyling) return;
    setSelectedStyle(newStyle);
    setRestyling(true);

    try {
      const res = await fetch('http://localhost:8000/api/render-style', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          clip_id: selectedClip.clip_id,
          style: newStyle
        }),
      });

      if (!res.ok) throw new Error('স্টাইল পরিবর্তন করতে সমস্যা হয়েছে।');

      const data = await res.json();
      const updated = {
        ...selectedClip,
        clip_id: data.clip_id,
        video_url: data.video_url,
        thumbnail_url: data.thumbnail_url,
        style: data.style,
      };

      setSelectedClip(updated);
      setClips((prev) =>
        prev.map((c) => (c.id === updated.id ? updated : c))
      );
    } catch (err: any) {
      alert(err.message || 'স্টাইল পরিবর্তন ব্যর্থ হয়েছে।');
    } finally {
      setRestyling(false);
    }
  };

  const handleCopyCaption = (clip: Clip) => {
    const textToCopy = `${clip.title}\n\n${clip.caption || ''}\n\n${clip.hashtags || ''}`.trim();
    navigator.clipboard.writeText(textToCopy);
    setCopiedText(true);
    setTimeout(() => setCopiedText(false), 2000);
  };

  const clearHistory = () => {
    setClips([]);
    setUrl('');
    setFile(null);
    setError(null);
    setCurrentStep(0);
    setStepMessage('');
    setCurrentSessionId('');
  };

  const getAspectRatioClass = (ratio?: string) => {
    if (ratio === '16:9') return 'aspect-[16/9] max-h-56';
    if (ratio === '1:1') return 'aspect-square max-h-72';
    if (ratio === '4:5') return 'aspect-[4/5] max-h-80';
    return 'aspect-[9/16] max-h-80';
  };

  return (
    <div className="min-h-screen bg-[#07090e] text-slate-100 flex flex-col font-sans selection:bg-indigo-500 selection:text-white">
      {/* Header */}
      <header className="border-b border-slate-800/80 bg-[#0b0f17]/90 backdrop-blur-md sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-600 via-purple-600 to-pink-500 flex items-center justify-center shadow-lg shadow-indigo-500/20">
              <Sparkles className="w-5 h-5 text-white animate-pulse" />
            </div>
            <div>
              <h1 className="text-lg font-bold bg-clip-text text-transparent bg-gradient-to-r from-white via-slate-100 to-slate-400">
                OpenShorts Studio
              </h1>
              <p className="text-[11px] text-slate-400 font-medium">
                AI Viral Shorts Maker • Direct Instagram Reels & Multi-Ratio HD
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden sm:flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-950/60 border border-indigo-700/40 text-indigo-300 text-xs font-semibold">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
              FastAPI + Gemini Active
            </div>
            {clips.length > 0 && (
              <button
                onClick={clearHistory}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-300 transition-all cursor-pointer"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                রিসেট ড্যাশবোর্ড
              </button>
            )}
          </div>
        </div>
      </header>

      {/* Main Container */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-8 flex flex-col gap-8">
        {/* Input Configuration Box */}
        <section className="bg-[#0f172a]/60 border border-slate-800/80 rounded-2xl p-5 sm:p-7 backdrop-blur-sm shadow-xl shadow-black/40">
          {/* Tabs */}
          <div className="flex border-b border-slate-800 pb-4 mb-6 gap-3">
            <button
              onClick={() => setActiveTab('url')}
              className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold transition-all cursor-pointer ${
                activeTab === 'url'
                  ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/30'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
              }`}
            >
              <YoutubeIcon className="w-4 h-4 text-red-500" />
              ইউটিউব লিঙ্ক (YouTube URL)
            </button>
            <button
              onClick={() => setActiveTab('upload')}
              className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold transition-all cursor-pointer ${
                activeTab === 'upload'
                  ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/30'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
              }`}
            >
              <Upload className="w-4 h-4 text-emerald-400" />
              ভিডিও আপলোড (Local File)
            </button>
          </div>

          {/* Tab Content */}
          {activeTab === 'url' ? (
            <div className="flex flex-col gap-2">
              <label className="text-xs font-semibold text-slate-300">
                ইউটিউব ভিডিও URL পেস্ট করুন:
              </label>
              <div className="relative">
                <input
                  type="text"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  placeholder="https://www.youtube.com/watch?v=..."
                  className="w-full bg-[#0b0f19] border border-slate-700/80 rounded-xl px-4 py-3 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 transition-all font-mono"
                  disabled={loading}
                />
              </div>
            </div>
          ) : (
            <div className="flex flex-col gap-2">
              <label className="text-xs font-semibold text-slate-300">
                কম্পিউটার থেকে ভিডিও ফাইল সিলেক্ট করুন (MP4 / MKV / MOV):
              </label>
              <div className="border-2 border-dashed border-slate-700/80 hover:border-indigo-500/80 rounded-xl p-6 text-center bg-[#0b0f19] transition-all cursor-pointer">
                <input
                  type="file"
                  accept="video/*"
                  onChange={(e) => setFile(e.target.files ? e.target.files[0] : null)}
                  className="hidden"
                  id="video-upload-input"
                  disabled={loading}
                />
                <label htmlFor="video-upload-input" className="cursor-pointer flex flex-col items-center gap-2">
                  <Upload className="w-8 h-8 text-indigo-400 animate-bounce" />
                  <span className="text-xs sm:text-sm font-medium text-slate-300">
                    {file ? file.name : 'ভিডিও ফাইল ড্র্যাগ করুন অথবা ক্লিক করে নির্বাচন করুন'}
                  </span>
                  <span className="text-[11px] text-slate-500">
                    সর্বোচ্চ সাইজ: 1.5GB (1080p রিকমেন্ডেড)
                  </span>
                </label>
              </div>
            </div>
          )}

          {/* 5-Dropdown Customization Grid */}
          <div className="mt-6 pt-5 border-t border-slate-800/80">
            <h3 className="text-xs font-bold text-slate-300 uppercase tracking-wider mb-4 flex items-center gap-2">
              <Layers className="w-4 h-4 text-indigo-400" />
              ক্লিপ কাস্টমাইজেশন অপশন
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
              {/* 1. Aspect Ratio - Direct Reels Setting */}
              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-2 flex items-center gap-1.5">
                  <Maximize2 className="w-3.5 h-3.5 text-pink-400" />
                  ভিডিও রেশিও (Aspect Ratio):
                </label>
                <div className="relative">
                  <select
                    value={aspectRatio}
                    onChange={(e) => setAspectRatio(e.target.value)}
                    disabled={loading}
                    className="w-full bg-[#0b0f19] border border-pink-500/50 rounded-xl px-3.5 py-2.5 text-xs text-slate-100 font-semibold focus:outline-none focus:border-pink-500 focus:ring-1 focus:ring-pink-500 appearance-none cursor-pointer transition-all"
                  >
                    <option value="9:16">📱 9:16 (Instagram Reels / TikTok / Shorts)</option>
                    <option value="4:5">📐 4:5 (Instagram Feed Portrait Standard)</option>
                    <option value="1:1">🟦 1:1 (Instagram / Facebook Square Post)</option>
                    <option value="16:9">🖥️ 16:9 (Landscape YouTube & Video Feed)</option>
                  </select>
                  <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-slate-400">
                    <ChevronDown className="w-4 h-4" />
                  </div>
                </div>
              </div>

              {/* 2. Clip Count */}
              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-2">
                  ক্লিপের সংখ্যা:
                </label>
                <div className="relative">
                  <select
                    value={numClips}
                    onChange={(e) => setNumClips(e.target.value)}
                    disabled={loading}
                    className="w-full bg-[#0b0f19] border border-slate-700/80 rounded-xl px-3.5 py-2.5 text-xs text-slate-100 font-medium focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 appearance-none cursor-pointer transition-all"
                  >
                    <option value="3 Clips">৩টি ভাইরাল ক্লিপ (3 Clips)</option>
                    <option value="5 Clips">৫টি ভাইরাল ক্লিপ (5 Clips)</option>
                    <option value="10 Clips">১০টি ভাইরাল ক্লিপ (10 Clips)</option>
                    <option value="15 Clips">১৫টি ভাইরাল ক্লিপ (15 Clips)</option>
                  </select>
                  <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-slate-400">
                    <ChevronDown className="w-4 h-4" />
                  </div>
                </div>
              </div>

              {/* 3. Duration */}
              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-2">
                  প্রতিটি ক্লিপের সময়:
                </label>
                <div className="relative">
                  <select
                    value={duration}
                    onChange={(e) => setDuration(e.target.value)}
                    disabled={loading}
                    className="w-full bg-[#0b0f19] border border-slate-700/80 rounded-xl px-3.5 py-2.5 text-xs text-slate-100 font-medium focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 appearance-none cursor-pointer transition-all"
                  >
                    <option value="15-30s (Short)">১৫-৩০ সেকেন্ড (Super Fast Hook)</option>
                    <option value="30-40s (Standard Viral)">৩০-৪০ সেকেন্ড (Standard Viral)</option>
                    <option value="40-60s (Extended)">৪০-৬০ সেকেন্ড (Story Payoff)</option>
                    <option value="60-90s (Long Short)">৬০-৯০ সেকেন্ড (In-depth Short)</option>
                  </select>
                  <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-slate-400">
                    <ChevronDown className="w-4 h-4" />
                  </div>
                </div>
              </div>

              {/* 4. Language */}
              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-2">
                  কথোপকথনের ভাষা:
                </label>
                <div className="relative">
                  <select
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    disabled={loading}
                    className="w-full bg-[#0b0f19] border border-slate-700/80 rounded-xl px-3.5 py-2.5 text-xs text-slate-100 font-medium focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 appearance-none cursor-pointer transition-all"
                  >
                    <option value="English">English</option>
                    <option value="Bengali (বাংলা)">Bengali (বাংলা)</option>
                    <option value="Hindi (हिंदी)">Hindi (हिंदी)</option>
                    <option value="Spanish">Spanish</option>
                    <option value="Auto Detect">⚡ অটো ডিটেক্ট (Auto Detect)</option>
                  </select>
                  <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-slate-400">
                    <ChevronDown className="w-4 h-4" />
                  </div>
                </div>
              </div>

              {/* 5. Focus Mode */}
              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-2 flex items-center gap-1.5">
                  <Camera className="w-3.5 h-3.5 text-indigo-400" />
                  ক্যামেরা / ফোকাস মোড:
                </label>
                <div className="relative">
                  <select
                    value={focusMode}
                    onChange={(e) => setFocusMode(e.target.value)}
                    disabled={loading}
                    className="w-full bg-[#0b0f19] border border-slate-700/80 rounded-xl px-3.5 py-2.5 text-xs text-slate-100 font-medium focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 appearance-none cursor-pointer transition-all"
                  >
                    <option value="auto">⚡ অটো ডিটেক্ট (Smart Auto Detect)</option>
                    <option value="gameplay">🎮 গেমপ্লে অ্যাকশন ফোকাস (Gameplay Action)</option>
                    <option value="face">🎙️ স্ট্রিমার / ফেস ফোকাস (Streamer / Face Focus)</option>
                    <option value="split">👥 পডকাস্ট ২-জন স্প্লিট স্ক্রিন (Podcast Split Screen)</option>
                  </select>
                  <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-slate-400">
                    <ChevronDown className="w-4 h-4" />
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Error Message */}
          {error && (
            <div className="mt-4 p-3 bg-red-950/60 border border-red-800/80 rounded-xl text-red-200 text-xs font-medium">
              ⚠️ {error}
            </div>
          )}

          {/* Generate Button */}
          <div className="mt-6">
            <button
              onClick={activeTab === 'url' ? handleGenerateUrl : handleGenerateUpload}
              disabled={loading}
              className={`w-full py-3.5 rounded-xl font-bold text-sm flex items-center justify-center gap-2 transition-all shadow-lg cursor-pointer ${
                loading
                  ? 'bg-slate-800 text-slate-400 cursor-not-allowed border border-slate-700'
                  : 'bg-gradient-to-r from-pink-600 via-purple-600 to-indigo-600 hover:from-pink-500 hover:via-purple-500 hover:to-indigo-500 text-white shadow-pink-600/30'
              }`}
            >
              {loading ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin text-pink-300" />
                  Instagram Reels ভিডিও প্রসেসিং হচ্ছে... একটু অপেক্ষা করুন
                </>
              ) : (
                <>
                  <Sparkles className="w-5 h-5 text-yellow-300" />
                  Instagram Reels তৈরি করুন (Generate {aspectRatio} Clips)
                </>
              )}
            </button>
          </div>
        </section>

        {/* Pipeline Execution Tracker */}
        {loading && (
          <section className="bg-[#0f172a]/60 border border-slate-800/80 rounded-2xl p-6 backdrop-blur-sm shadow-xl">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-bold text-slate-200 flex items-center gap-2">
                <Loader2 className="w-4 h-4 animate-spin text-indigo-400" />
                AI প্রসেসিং পাইপলাইন স্ট্যাটাস
              </h3>
              <span className="text-xs font-mono text-indigo-400">
                Step {currentStep} of 5
              </span>
            </div>

            <p className="text-xs font-medium text-slate-300 mb-5 bg-[#0b0f19] px-3.5 py-2 rounded-lg border border-slate-800">
              {stepMessage}
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-5 gap-2.5">
              {[
                { title: '1. অডিও এক্সট্র্যাক্ট', desc: '16kHz Mono PCM' },
                { title: '2. ট্রান্সক্রিপশন', desc: 'Faster-Whisper AI' },
                { title: '3. ডায়ালগ বিশ্লেষণ', desc: 'Unique Captions & Tags' },
                { title: '4. Reels ফ্রেম লক', desc: `${aspectRatio} Reels Mode` },
                { title: '5. ভিডিও রেন্ডারিং', desc: 'Instagram Meta Compliant' },
              ].map((step, idx) => {
                const stepNum = idx + 1;
                const isDone = currentStep > stepNum;
                const isCurrent = currentStep === stepNum;
                return (
                  <div
                    key={idx}
                    className={`p-3 rounded-xl border text-center transition-all ${
                      isDone
                        ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-300'
                        : isCurrent
                        ? 'bg-indigo-950/60 border-indigo-600 text-indigo-200 animate-pulse'
                        : 'bg-[#0b0f19]/60 border-slate-800/60 text-slate-500'
                    }`}
                  >
                    <div className="flex items-center justify-center gap-1.5 mb-1">
                      {isDone ? (
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                      ) : (
                        <div
                          className={`w-2 h-2 rounded-full ${
                            isCurrent ? 'bg-indigo-400' : 'bg-slate-700'
                          }`}
                        />
                      )}
                      <span className="text-[11px] font-bold">{step.title}</span>
                    </div>
                    <span className="text-[10px] block opacity-80">{step.desc}</span>
                  </div>
                );
              })}
            </div>
          </section>
        )}

        {/* Results Section */}
        {clips.length > 0 && (
          <section className="flex flex-col gap-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b border-slate-800 pb-3 gap-3">
              <div>
                <h2 className="text-base sm:text-lg font-bold text-slate-100 flex items-center gap-2">
                  <Flame className="w-5 h-5 text-orange-500 fill-orange-500" />
                  Instagram Reels প্রস্তুতকৃত ক্লিপ ({clips.length}টি)
                </h2>
                <p className="text-xs text-slate-400">
                  সরাসরি ডাউনলোড করে Instagram Reels বা Facebook Reels-এ পোস্ট করুন। কোনো রেশিও এরর আসবে না।
                </p>
              </div>

              {/* 1-Click Batch ZIP Download */}
              {currentSessionId && (
                <a
                  href={`http://localhost:8000/api/download-zip/${currentSessionId}`}
                  download
                  className="px-4 py-2 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white rounded-xl text-xs font-bold flex items-center gap-2 transition-all shadow-lg shadow-emerald-600/20 self-start sm:self-auto cursor-pointer"
                >
                  <Archive className="w-4 h-4" />
                  সবগুলো ডাউনলোড করুন (.ZIP)
                </a>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {clips.map((clip) => (
                <div
                  key={clip.id}
                  className="bg-[#0f172a]/70 border border-slate-800/80 hover:border-pink-500/60 rounded-2xl overflow-hidden transition-all duration-300 flex flex-col group shadow-lg hover:shadow-pink-500/10"
                >
                  {/* Thumbnail / Player Area */}
                  <div
                    onClick={() => {
                      setSelectedClip(clip);
                      setSelectedStyle(clip.style || 'mrbeast');
                    }}
                    className={`relative ${getAspectRatioClass(clip.aspect_ratio)} bg-black cursor-pointer overflow-hidden flex items-center justify-center`}
                  >
                    <img
                      src={clip.thumbnail_url}
                      alt={clip.title}
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                      onError={(e: any) => {
                        e.target.src = 'https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=600&auto=format&fit=crop&q=60';
                      }}
                    />
                    <div className="absolute inset-0 bg-gradient-to-t from-black/90 via-black/20 to-transparent flex flex-col justify-between p-3.5">
                      <div className="flex items-center justify-between">
                        <span className="px-2.5 py-1 rounded-full bg-pink-600/90 text-white text-[11px] font-bold flex items-center gap-1 shadow-md">
                          <Flame className="w-3 h-3 fill-white" />
                          {clip.virality_score}% Viral
                        </span>
                        <span className="px-2.5 py-1 rounded-full bg-black/70 backdrop-blur-md text-white text-[11px] font-mono">
                          {clip.duration}
                        </span>
                      </div>

                      <div className="w-12 h-12 rounded-full bg-pink-600/90 text-white flex items-center justify-center self-center shadow-lg group-hover:scale-110 transition-transform">
                        <Play className="w-5 h-5 fill-white ml-0.5" />
                      </div>

                      <div className="text-[11px] text-slate-300 line-clamp-1 font-medium bg-black/60 px-2 py-1 rounded-md backdrop-blur-sm">
                        ⏱️ {clip.start_time} - {clip.end_time}
                      </div>
                    </div>
                  </div>

                  {/* Info Body */}
                  <div className="p-4 flex flex-col flex-1 justify-between gap-3">
                    <div>
                      <h3 className="text-sm font-bold text-slate-100 line-clamp-1 group-hover:text-pink-400 transition-colors">
                        {clip.title}
                      </h3>
                      <p className="text-xs text-indigo-300 font-medium mt-1 line-clamp-1">
                        🎯 হুক: {clip.hook}
                      </p>
                      <p className="text-[11px] text-slate-400 mt-1 line-clamp-2">
                        💬 {clip.caption}
                      </p>
                      <p className="text-[10px] text-pink-400 font-mono mt-1 line-clamp-1">
                        {clip.hashtags}
                      </p>
                    </div>

                    <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between gap-2">
                      <span className="text-[10px] font-semibold text-pink-300 bg-pink-950/40 px-2 py-1 rounded-md border border-pink-800/40">
                        {clip.layout}
                      </span>

                      <div className="flex items-center gap-1.5">
                        <button
                          onClick={() => {
                            setSelectedClip(clip);
                            setSelectedStyle(clip.style || 'mrbeast');
                          }}
                          className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold flex items-center gap-1 transition-all cursor-pointer"
                        >
                          প্লে ও এডিট
                        </button>
                        <a
                          href={`http://localhost:8000/api/download/${clip.clip_id}`}
                          download
                          className="p-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg text-xs transition-all flex items-center justify-center"
                          title="ইনস্ট্যান্ট ডাউনলোড করুন"
                        >
                          <Download className="w-4 h-4" />
                        </a>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}
      </main>

      {/* Video Preview & Live Subtitle Restyler Modal */}
      {selectedClip && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-md flex items-center justify-center p-4">
          <div className="bg-[#0f172a] border border-slate-800 rounded-3xl max-w-4xl w-full overflow-hidden shadow-2xl flex flex-col md:flex-row max-h-[90vh]">
            {/* Left: Responsive Video Player Container */}
            <div className="md:w-1/2 bg-black flex items-center justify-center p-3 relative">
              <video
                key={selectedClip.video_url}
                src={selectedClip.video_url}
                controls
                autoPlay
                className={`max-h-[75vh] w-auto rounded-2xl shadow-xl ${getAspectRatioClass(selectedClip.aspect_ratio)} object-contain`}
              />
              {restyling && (
                <div className="absolute inset-0 bg-black/70 flex flex-col items-center justify-center gap-2 rounded-2xl backdrop-blur-sm">
                  <Loader2 className="w-8 h-8 animate-spin text-pink-400" />
                  <span className="text-xs text-slate-200 font-semibold">
                    নতুন সাবটাইটেল স্টাইল রেন্ডার হচ্ছে...
                  </span>
                </div>
              )}
            </div>

            {/* Right: Controls & Presets */}
            <div className="md:w-1/2 p-6 flex flex-col justify-between overflow-y-auto">
              <div>
                <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                  <span className="text-xs font-bold text-pink-400 flex items-center gap-1.5">
                    <Flame className="w-4 h-4 fill-pink-400" />
                    {selectedClip.virality_score}% Viral Score
                  </span>
                  <button
                    onClick={() => setSelectedClip(null)}
                    className="p-1.5 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800 transition-all cursor-pointer"
                  >
                    <X className="w-5 h-5 text-red-400" />
                  </button>
                </div>

                <h3 className="text-base font-bold text-slate-100 mt-3">
                  {selectedClip.title}
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  ⏱️ টাইম: {selectedClip.start_time} - {selectedClip.end_time} ({selectedClip.duration}) • <span className="text-pink-400 font-semibold">{selectedClip.aspect_ratio || '9:16'} Instagram Reels</span>
                </p>

                {/* AI Social Caption & Tags Box */}
                <div className="mt-4 p-3.5 bg-[#0b0f19] border border-slate-800 rounded-xl">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-bold text-pink-300 flex items-center gap-1">
                      <Share2 className="w-3.5 h-3.5" />
                      এই ক্লিপের নির্দিষ্ট AI ক্যাপশন ও ট্যাগ
                    </span>
                    <button
                      onClick={() => handleCopyCaption(selectedClip)}
                      className="flex items-center gap-1 px-2.5 py-1 bg-pink-600/80 hover:bg-pink-600 text-white rounded-md text-[11px] font-semibold transition-all cursor-pointer"
                    >
                      {copiedText ? (
                        <>
                          <Check className="w-3 h-3 text-emerald-300" />
                          কপি হয়েছে!
                        </>
                      ) : (
                        <>
                          <Copy className="w-3 h-3" />
                          কপি করুন
                        </>
                      )}
                    </button>
                  </div>
                  <p className="text-xs text-slate-200 leading-relaxed font-sans font-medium">
                    {selectedClip.caption || `${selectedClip.title} 🔥`}
                  </p>
                  <p className="text-[11px] text-pink-400 font-mono mt-2 font-medium">
                    {selectedClip.hashtags || '#Reels #Shorts #Viral'}
                  </p>
                </div>

                {/* Subtitle Style Selector */}
                <div className="mt-5">
                  <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider mb-3 flex items-center gap-1.5">
                    <Type className="w-4 h-4 text-indigo-400" />
                    সাবটাইটেল স্টাইল নির্বাচন করুন:
                  </h4>
                  <div className="grid grid-cols-2 gap-2.5">
                    {stylePresets.map((st) => (
                      <button
                        key={st.id}
                        disabled={restyling}
                        onClick={() => handleApplyStyle(st.id)}
                        className={`p-3 rounded-xl border text-left transition-all cursor-pointer ${
                          selectedStyle === st.id
                            ? 'border-indigo-500 bg-indigo-950/40 ring-1 ring-indigo-500'
                            : 'border-slate-800 bg-[#0b0f19] hover:border-slate-700'
                        }`}
                      >
                        <div className="flex items-center justify-between mb-1">
                          <span className="text-xs font-bold text-slate-200">
                            {st.label}
                          </span>
                          <span className={`w-3.5 h-3.5 rounded-full ${st.color}`} />
                        </div>
                        <p className="text-[10px] text-slate-400 leading-tight">
                          {st.desc}
                        </p>
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              {/* Action Buttons */}
              <div className="mt-6 pt-4 border-t border-slate-800 flex items-center gap-3">
                <a
                  href={`http://localhost:8000/api/download/${selectedClip.clip_id}`}
                  download
                  className="flex-1 py-3 bg-gradient-to-r from-pink-600 via-purple-600 to-indigo-600 hover:from-pink-500 hover:via-purple-500 hover:to-indigo-500 text-white rounded-xl text-xs sm:text-sm font-bold flex items-center justify-center gap-2 transition-all shadow-lg shadow-pink-600/20"
                >
                  <Download className="w-4 h-4" />
                  Instagram Reels ডাউনলোড করুন (1080x1920)
                </a>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}