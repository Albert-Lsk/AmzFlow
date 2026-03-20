import React, { useState } from 'react';
import './App.css';
import CompetitorGrid from './components/CompetitorGrid';
import CopyPanel from './components/CopyPanel';
import SearchForm from './components/SearchForm';
import SearchRunSummary from './components/SearchRunSummary';
import { fetchCompetitors, generateRuleCopy } from './services/api';

const INITIAL_VISIBLE_COMPETITORS = 3;
const LOAD_MORE_STEP = 3;
const MAX_COMPETITORS = 10;

function App() {
  const [copyStyle, setCopyStyle] = useState('balanced');
  const [keyword, setKeyword] = useState('');
  const [competitors, setCompetitors] = useState([]);
  const [inputMode, setInputMode] = useState('keyword');
  const [targetProduct, setTargetProduct] = useState(null);
  const [visibleCompetitorCount, setVisibleCompetitorCount] = useState(INITIAL_VISIBLE_COMPETITORS);
  const [searchMeta, setSearchMeta] = useState(null);
  const [copyResult, setCopyResult] = useState(null);
  const [copyLoading, setCopyLoading] = useState(false);
  const [copyError, setCopyError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSearch = async () => {
    if (!keyword.trim()) {
      setError({ message: '请输入搜索关键词', code: 'EMPTY_KEYWORD' });
      return;
    }

    setLoading(true);
    setError(null);
    setCompetitors([]);
    setInputMode('keyword');
    setTargetProduct(null);
    setVisibleCompetitorCount(INITIAL_VISIBLE_COMPETITORS);
    setSearchMeta(null);
    setCopyResult(null);
    setCopyError(null);

    try {
      const response = await fetchCompetitors(keyword, MAX_COMPETITORS);
      setCompetitors(response.competitors);
      setInputMode(response.input_mode ?? response.meta?.input_mode ?? 'keyword');
      setTargetProduct(response.target_product ?? null);
      setVisibleCompetitorCount(Math.min(INITIAL_VISIBLE_COMPETITORS, response.competitors.length));
      setSearchMeta(response.meta ?? null);
    } catch (err) {
      console.error('获取竞品数据失败:', err);
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateCopy = async () => {
    if (!searchMeta?.record_id) {
      setCopyError({ message: '请先完成一次竞品搜索', code: 'MISSING_SEARCH_RECORD' });
      return;
    }

    setCopyLoading(true);
    setCopyError(null);

    try {
      const response = await generateRuleCopy(searchMeta.record_id, copyStyle);
      setCopyResult(response);
    } catch (err) {
      console.error('生成规则文案失败:', err);
      setCopyError(err);
    } finally {
      setCopyLoading(false);
    }
  };

  const handleLoadMoreCompetitors = () => {
    setVisibleCompetitorCount((current) => Math.min(current + LOAD_MORE_STEP, competitors.length));
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* 顶部导航栏 */}
      <nav className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            <div className="flex items-center">
              <h1 className="text-xl font-bold text-gray-900">AmzFlow</h1>
            </div>
            <div className="flex items-center">
              <span className="text-sm text-gray-500">竞品驱动的电商内容自动化工具</span>
            </div>
          </div>
        </div>
      </nav>

      {/* 主内容区域 */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <SearchForm
          keyword={keyword}
          loading={loading}
          onKeywordChange={setKeyword}
          onSubmit={handleSearch}
        />

        {error && (
          <div className="mb-8 p-4 bg-red-100 text-red-700 rounded-md border border-red-200">
            <div className="font-medium">{error.message}</div>
            {error.code && (
              <div className="mt-1 text-sm text-red-600">错误代码：{error.code}</div>
            )}
          </div>
        )}

        <SearchRunSummary meta={searchMeta} competitorCount={competitors.length} />

        {/* 竞品展示区域 */}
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
        />

        {/* 无数据提示 */}
        {!loading && competitors.length === 0 && !targetProduct && !error && (
          <div className="text-center py-12">
            <div className="text-gray-400 mb-4">🔍</div>
            <h3 className="text-lg font-medium text-gray-900 mb-1">开始竞品调研</h3>
            <p className="text-gray-500">输入关键词或 ASIN，默认先展示 Top3，并支持继续加载到 Top10</p>
          </div>
        )}
      </main>

      {/* 页脚 */}
      <footer className="bg-white border-t mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <p className="text-center text-gray-500 text-sm">
            AmzFlow - 竞品驱动的电商内容自动化工具
          </p>
        </div>
      </footer>
    </div>
  );
}

export default App;
