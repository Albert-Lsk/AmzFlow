import React, { useEffect, useState } from "react";
import "./App.css";
import CompetitorGrid from "./components/CompetitorGrid";
import CopyPanel from "./components/CopyPanel";
import HistoryPanel from "./components/HistoryPanel";
import ImageBriefPanel from "./components/ImageBriefPanel";
import SearchForm from "./components/SearchForm";
import SearchRunSummary from "./components/SearchRunSummary";
import {
  fetchCompetitors,
  fetchHistoryRecord,
  fetchSearchHistory,
  generateImageBrief,
  generateRuleCopy,
} from "./services/api";

const INITIAL_VISIBLE_COMPETITORS = 3;
const LOAD_MORE_STEP = 3;
const MAX_COMPETITORS = 10;
const HISTORY_LIMIT = 12;

function buildCopyPlainText(copyResult) {
  const copy = copyResult?.copy ?? {};
  const bullets = Array.isArray(copy.bullets) ? copy.bullets : [];
  const lines = [
    copy.amazon_title ?? copy.suggested_title ?? copy.title ?? "",
    "",
    copy.hero_hook ?? copy.hook ?? "",
    "",
    ...bullets.map((bullet, index) => `${index + 1}. ${bullet.heading ?? `要点 ${index + 1}`}\n${bullet.body ?? bullet.text ?? ""}`),
    "",
    copy.description_paragraph ?? copy.description ?? "",
    "",
    `CTA: ${copy.cta ?? ""}`,
  ];

  return lines.filter((line) => typeof line === "string").join("\n").trim();
}

function downloadJson(filename, payload) {
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json;charset=utf-8" });
  const objectUrl = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(objectUrl);
}

function App() {
  const [copyStyle, setCopyStyle] = useState("balanced");
  const [keyword, setKeyword] = useState("");
  const [competitors, setCompetitors] = useState([]);
  const [inputMode, setInputMode] = useState("keyword");
  const [targetProduct, setTargetProduct] = useState(null);
  const [visibleCompetitorCount, setVisibleCompetitorCount] = useState(INITIAL_VISIBLE_COMPETITORS);
  const [searchMeta, setSearchMeta] = useState(null);
  const [copyResult, setCopyResult] = useState(null);
  const [imageBriefResult, setImageBriefResult] = useState(null);
  const [copyLoading, setCopyLoading] = useState(false);
  const [imageBriefLoading, setImageBriefLoading] = useState(false);
  const [copyError, setCopyError] = useState(null);
  const [imageBriefError, setImageBriefError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [historyItems, setHistoryItems] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState(null);
  const [selectedRecordId, setSelectedRecordId] = useState(null);

  const refreshHistory = async () => {
    setHistoryLoading(true);
    setHistoryError(null);

    try {
      const response = await fetchSearchHistory(HISTORY_LIMIT);
      setHistoryItems(response.items ?? []);
    } catch (err) {
      console.error("获取历史记录失败:", err);
      setHistoryError(err);
    } finally {
      setHistoryLoading(false);
    }
  };

  useEffect(() => {
    refreshHistory();
  }, []);

  const handleSearch = async () => {
    if (!keyword.trim()) {
      setError({ message: "请输入搜索关键词", code: "EMPTY_KEYWORD" });
      return;
    }

    setLoading(true);
    setError(null);
    setCompetitors([]);
    setInputMode("keyword");
    setTargetProduct(null);
    setVisibleCompetitorCount(INITIAL_VISIBLE_COMPETITORS);
    setSearchMeta(null);
    setCopyResult(null);
    setImageBriefResult(null);
    setCopyError(null);
    setImageBriefError(null);

    try {
      const response = await fetchCompetitors(keyword, MAX_COMPETITORS);
      setKeyword(response.meta?.keyword ?? keyword.trim());
      setCompetitors(response.competitors ?? []);
      setInputMode(response.input_mode ?? response.meta?.input_mode ?? "keyword");
      setTargetProduct(response.target_product ?? null);
      setVisibleCompetitorCount(Math.min(INITIAL_VISIBLE_COMPETITORS, (response.competitors ?? []).length));
      setSearchMeta(response.meta ?? null);
      setSelectedRecordId(response.meta?.record_id ?? null);
      await refreshHistory();
    } catch (err) {
      console.error("获取竞品数据失败:", err);
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateCopy = async () => {
    if (!searchMeta?.record_id) {
      setCopyError({ message: "请先完成一次竞品搜索", code: "MISSING_SEARCH_RECORD" });
      return;
    }

    setCopyLoading(true);
    setCopyError(null);

    try {
      const response = await generateRuleCopy(searchMeta.record_id, copyStyle);
      setCopyResult(response);
      await refreshHistory();
    } catch (err) {
      console.error("生成规则文案失败:", err);
      setCopyError(err);
    } finally {
      setCopyLoading(false);
    }
  };

  const handleGenerateImageBrief = async () => {
    if (!searchMeta?.record_id) {
      setImageBriefError({ message: "请先完成一次竞品搜索", code: "MISSING_SEARCH_RECORD" });
      return;
    }

    setImageBriefLoading(true);
    setImageBriefError(null);

    try {
      const response = await generateImageBrief(searchMeta.record_id);
      setImageBriefResult(response);
    } catch (err) {
      console.error("生成图片 Brief 失败:", err);
      setImageBriefError(err);
    } finally {
      setImageBriefLoading(false);
    }
  };

  const handleOpenHistoryRecord = async (recordId) => {
    setHistoryError(null);

    try {
      const response = await fetchHistoryRecord(recordId);
      const search = response.search;
      setSelectedRecordId(recordId);
      setKeyword(search.meta?.keyword ?? "");
      setCompetitors(search.competitors ?? []);
      setInputMode(search.input_mode ?? search.meta?.input_mode ?? "keyword");
      setTargetProduct(search.target_product ?? null);
      setVisibleCompetitorCount(Math.min(INITIAL_VISIBLE_COMPETITORS, (search.competitors ?? []).length));
      setSearchMeta(search.meta ?? null);
      setCopyResult(response.copy ? { copy: response.copy, meta: response.copy_meta } : null);
      setCopyStyle(response.copy_meta?.style ?? response.copy?.style ?? "balanced");
      setImageBriefResult(response.image_brief ? { brief: response.image_brief, meta: response.image_meta } : null);
      setError(null);
      setCopyError(null);
      setImageBriefError(null);
    } catch (err) {
      console.error("加载历史记录失败:", err);
      setHistoryError(err);
    }
  };

  const handleLoadMoreCompetitors = () => {
    setVisibleCompetitorCount((current) => Math.min(current + LOAD_MORE_STEP, competitors.length));
  };

  const handleDownloadSearchJson = () => {
    if (!searchMeta?.record_id) {
      return;
    }

    downloadJson(`${searchMeta.record_id}-search.json`, {
      input_mode: inputMode,
      target_product: targetProduct,
      competitors,
      meta: searchMeta,
    });
  };

  const handleDownloadCopyJson = () => {
    if (!searchMeta?.record_id || !copyResult) {
      return;
    }

    downloadJson(`${searchMeta.record_id}-copy.json`, copyResult);
  };

  const handleCopyPlainText = async () => {
    if (!copyResult) {
      return;
    }

    const text = buildCopyPlainText(copyResult);
    if (!text) {
      return;
    }

    if (navigator.clipboard?.writeText) {
      try {
        await navigator.clipboard.writeText(text);
      } catch (copyErr) {
        console.error("复制文案失败:", copyErr);
      }
    }
  };

  const handleDownloadImageBriefJson = () => {
    if (!searchMeta?.record_id || !imageBriefResult) {
      return;
    }

    downloadJson(`${searchMeta.record_id}-image-brief.json`, imageBriefResult);
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <nav className="bg-white shadow">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <div className="flex items-center">
            <h1 className="text-xl font-bold text-gray-900">AmzFlow</h1>
          </div>
          <div className="flex items-center">
            <span className="text-sm text-gray-500">竞品驱动的电商内容自动化工具</span>
          </div>
        </div>
      </nav>

      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="grid gap-8 xl:grid-cols-[340px_minmax(0,1fr)]">
          <aside>
            <HistoryPanel
              items={historyItems}
              loading={historyLoading}
              error={historyError}
              selectedRecordId={selectedRecordId}
              onRefresh={refreshHistory}
              onOpenRecord={handleOpenHistoryRecord}
            />
          </aside>

          <div>
            <SearchForm keyword={keyword} loading={loading} onKeywordChange={setKeyword} onSubmit={handleSearch} />

            {error && (
              <div className="mb-8 rounded-md border border-red-200 bg-red-100 p-4 text-red-700">
                <div className="font-medium">{error.message}</div>
                {error.code && <div className="mt-1 text-sm text-red-600">错误代码：{error.code}</div>}
              </div>
            )}

            <SearchRunSummary meta={searchMeta} competitorCount={competitors.length} onDownloadJson={handleDownloadSearchJson} />

            {(targetProduct || competitors.length > 0) && (
              <CompetitorGrid
                inputMode={inputMode}
                targetProduct={targetProduct}
                competitors={competitors}
                visibleCount={visibleCompetitorCount}
                onLoadMore={handleLoadMoreCompetitors}
              />
            )}

            <CopyPanel
              searchMeta={searchMeta}
              copyResult={copyResult}
              selectedStyle={copyStyle}
              loading={copyLoading}
              error={copyError}
              onStyleChange={setCopyStyle}
              onGenerate={handleGenerateCopy}
              onCopyText={handleCopyPlainText}
              onDownloadJson={handleDownloadCopyJson}
            />

            <ImageBriefPanel
              searchMeta={searchMeta}
              imageBriefResult={imageBriefResult}
              loading={imageBriefLoading}
              error={imageBriefError}
              onGenerate={handleGenerateImageBrief}
              onDownloadJson={handleDownloadImageBriefJson}
            />

            {!loading && competitors.length === 0 && !targetProduct && !error && (
              <div className="py-12 text-center">
                <div className="mb-4 text-gray-400">🔍</div>
                <h3 className="mb-1 text-lg font-medium text-gray-900">开始竞品调研</h3>
                <p className="text-gray-500">输入关键词或 ASIN，先拿到竞品池，再继续生成规则文案和图片 brief。</p>
              </div>
            )}
          </div>
        </div>
      </main>

      <footer className="mt-12 bg-white border-t">
        <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
          <p className="text-center text-sm text-gray-500">AmzFlow - 竞品驱动的电商内容自动化工具</p>
        </div>
      </footer>
    </div>
  );
}

export default App;
