function ImageBriefPanel({ searchMeta, imageBriefResult, loading, error, onGenerate, onDownloadJson }) {
  if (!searchMeta) {
    return null;
  }

  const brief = imageBriefResult?.brief ?? null;
  const meta = imageBriefResult?.meta ?? null;

  return (
    <section className="mt-8 rounded-lg bg-white p-6 shadow">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">图片工作流 v1</h2>
          <p className="text-sm text-gray-500">先生成图片 brief，用来衔接后续 AI 出图或设计师执行，不急着碰图像模型。</p>
        </div>
        <div className="flex flex-col gap-2 sm:flex-row">
          <button
            type="button"
            onClick={onGenerate}
            disabled={loading}
            className="rounded-md bg-slate-900 px-4 py-2 text-white hover:bg-slate-800 disabled:opacity-50"
          >
            {loading ? "生成中..." : "生成图片 Brief"}
          </button>
          {brief && (
            <button
              type="button"
              onClick={onDownloadJson}
              className="rounded-md border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              下载 Brief JSON
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="mt-4 rounded-md border border-amber-200 bg-amber-50 p-4 text-amber-900">
          <div className="font-medium">{error.message}</div>
          {error.code && <div className="mt-1 text-sm">错误代码：{error.code}</div>}
        </div>
      )}

      {brief && (
        <div className="mt-6 space-y-5">
          <div>
            <div className="text-xs uppercase tracking-wide text-gray-400">Brief 标题</div>
            <div className="mt-1 text-xl font-semibold text-gray-900">{brief.brief_title}</div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div>
              <div className="text-xs uppercase tracking-wide text-gray-400">产品聚焦</div>
              <p className="mt-1 text-gray-700">{brief.product_focus}</p>
            </div>
            <div>
              <div className="text-xs uppercase tracking-wide text-gray-400">视觉方向</div>
              <p className="mt-1 text-gray-700">{brief.visual_direction}</p>
            </div>
          </div>

          <div>
            <div className="text-xs uppercase tracking-wide text-gray-400">素材备注</div>
            <ul className="mt-2 space-y-2 text-gray-700">
              {(brief.asset_notes ?? []).map((note, index) => (
                <li key={index}>{index + 1}. {note}</li>
              ))}
            </ul>
          </div>

          <div>
            <div className="text-xs uppercase tracking-wide text-gray-400">逐张出图卡片</div>
            <div className="mt-3 grid gap-4 lg:grid-cols-2">
              {(brief.cards ?? []).map((card, index) => (
                <div key={index} className="rounded-lg border border-gray-200 p-4">
                  <div className="text-sm font-semibold text-slate-900">{card.slot}</div>
                  <div className="mt-2 text-sm text-slate-700">目标：{card.objective}</div>
                  <div className="mt-2 text-base font-medium text-gray-900">{card.headline}</div>
                  <div className="mt-1 text-sm text-gray-600">{card.subheadline}</div>
                  <div className="mt-3 rounded-md bg-slate-50 px-3 py-2 text-sm text-slate-700">
                    视觉重点：{card.visual_focus}
                  </div>
                  <div className="mt-3 text-sm text-gray-700">
                    <div className="font-medium text-gray-900">必须出现</div>
                    <div className="mt-1">{(card.must_show ?? []).join(" / ") || "无"}</div>
                  </div>
                  <div className="mt-3 text-sm text-gray-700">
                    <div className="font-medium text-gray-900">建议叠字</div>
                    <div className="mt-1">{(card.overlays ?? []).join(" / ") || "无"}</div>
                  </div>
                  <div className="mt-3 text-sm text-gray-700">
                    <div className="font-medium text-gray-900">避免事项</div>
                    <div className="mt-1">{(card.avoid ?? []).join(" / ") || "无"}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {meta && (
            <div className="space-y-1 border-t pt-4 text-sm text-gray-500">
              <div>生成模式：{meta.mode ?? "template"}</div>
              <div>来源搜索文件：{meta.source_listings_file ?? "未提供"}</div>
              <div>来源文案文件：{meta.source_copy_file ?? "未提供"}</div>
              <div>导出文件：{meta.output_file ?? "未提供"}</div>
            </div>
          )}
        </div>
      )}
    </section>
  );
}

export default ImageBriefPanel;
