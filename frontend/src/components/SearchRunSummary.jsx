function SearchRunSummary({ meta, competitorCount }) {
  if (!meta) {
    return null;
  }

  return (
    <div className="mb-8 bg-blue-50 border border-blue-100 rounded-lg p-4">
      <div className="flex flex-col gap-2 text-sm text-blue-900">
        <div className="font-semibold">最近一次搜索已存档</div>
        <div>输入模式：{meta.input_mode === "asin" ? "ASIN 单品" : "关键词类目"}</div>
        <div>关键词：{meta.keyword}</div>
        {meta.target_asin && <div>目标 ASIN：{meta.target_asin}</div>}
        <div>竞品数量：{meta.total_competitors || competitorCount}</div>
        <div>存档时间：{meta.saved_at}</div>
        <div>记录 ID：{meta.record_id}</div>
        <div>原始结果：{meta.listings_file}</div>
        <div>导出摘要：{meta.output_file}</div>
      </div>
    </div>
  );
}

export default SearchRunSummary;
