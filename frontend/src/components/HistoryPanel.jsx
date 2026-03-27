function HistoryPanel({ items, loading, error, selectedRecordId, onRefresh, onOpenRecord }) {
  return (
    <section className="rounded-lg bg-white p-6 shadow">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">历史资产</h2>
          <p className="text-sm text-gray-500">最近的搜索记录会保留在这里，点击即可回看竞品、文案和图片 brief。</p>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="rounded-md border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
        >
          {loading ? "刷新中..." : "刷新历史"}
        </button>
      </div>

      {error && (
        <div className="mt-4 rounded-md border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          {error.message}
        </div>
      )}

      <div className="mt-4 space-y-3">
        {items.length === 0 && !loading && (
          <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-5 text-sm text-slate-600">
            还没有历史记录。先做一次搜索，资产池就会自己长出来。
          </div>
        )}

        {items.map((item) => {
          const isActive = selectedRecordId === item.record_id;
          return (
            <button
              key={item.record_id}
              type="button"
              onClick={() => onOpenRecord(item.record_id)}
              className={`w-full rounded-lg border p-4 text-left transition ${
                isActive ? "border-slate-900 bg-slate-50" : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-semibold text-slate-900">{item.keyword}</span>
                    <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs text-slate-600">
                      {item.input_mode === "asin" ? "ASIN 单品" : "关键词类目"}
                    </span>
                    {item.has_copy && (
                      <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-xs text-emerald-700">
                        已有文案 {item.copy_style ? `· ${item.copy_style}` : ""}
                      </span>
                    )}
                  </div>
                  <div className="text-sm text-slate-600">记录 ID：{item.record_id}</div>
                  <div className="text-sm text-slate-600">
                    竞品数量：{item.total_competitors}
                    {item.target_asin ? ` · 目标 ASIN：${item.target_asin}` : ""}
                  </div>
                  {item.title_preview && <div className="text-sm text-slate-700">文案标题预览：{item.title_preview}</div>}
                </div>
                <div className="text-sm text-slate-500">{item.saved_at}</div>
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}

export default HistoryPanel;
