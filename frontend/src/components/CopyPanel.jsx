const STYLE_OPTIONS = [
  { value: "balanced", label: "平衡转化" },
  { value: "conversion", label: "转化优先" },
  { value: "feature", label: "功能拆解" },
  { value: "premium", label: "高客单溢价" },
];

const INPUT_MODE_LABELS = {
  keyword_cluster: "类目竞争模式",
  asin_focus: "ASIN 单品模式",
  keyword: "关键词模式",
  asin: "ASIN 模式",
};

function ensureArray(value) {
  return Array.isArray(value) ? value : [];
}

function isText(value) {
  return typeof value === "string" && value.trim().length > 0;
}

function normalizeBullets(bullets) {
  return ensureArray(bullets)
    .map((bullet, index) => {
      if (typeof bullet === "string") {
        return {
          heading: `要点 ${index + 1}`,
          body: bullet,
          proofHint: "",
          scenario: "",
        };
      }

      return {
        heading: bullet?.heading ?? bullet?.title ?? `要点 ${index + 1}`,
        body: bullet?.body ?? bullet?.text ?? "",
        proofHint: bullet?.proof_hint ?? bullet?.proofHint ?? "",
        scenario: bullet?.scenario ?? "",
      };
    })
    .filter((bullet) => isText(bullet.heading) || isText(bullet.body));
}

function CopyPanel({
  searchMeta,
  copyResult,
  selectedStyle,
  loading,
  error,
  onStyleChange,
  onGenerate,
  onCopyText,
  onDownloadJson,
}) {
  if (!searchMeta) {
    return null;
  }

  const copy = copyResult?.copy ?? {};
  const meta = copyResult?.meta ?? {};
  const fallbackStyleLabel =
    STYLE_OPTIONS.find((option) => option.value === (copy.style ?? meta.style ?? selectedStyle))?.label ?? "规则文案";
  const amazonTitle = copy.amazon_title ?? copy.suggested_title ?? copy.title ?? "";
  const titleOptions = ensureArray(copy.title_options);
  const normalizedTitleOptions = titleOptions.length > 0 ? titleOptions : ensureArray(amazonTitle ? [amazonTitle] : []);
  const keyAngles = ensureArray(copy.key_angles ?? copy.core_benefits);
  const proofPoints = ensureArray(copy.proof_points ?? copy.trust_points);
  const bullets = normalizeBullets(copy.bullets ?? copy.bullet_points);
  const differentiationNotes = ensureArray(copy.differentiation_notes ?? copy.differentiators);
  const searchTermSeeds = ensureArray(copy.search_term_seeds ?? copy.keyword_seeds);
  const heroHook = copy.hero_hook ?? copy.hook ?? "";
  const targetAudience = copy.target_audience ?? copy.audience ?? "";
  const positioning = copy.positioning ?? "";
  const descriptionParagraph = copy.description_paragraph ?? copy.description ?? "";
  const cta = copy.cta ?? "";
  const inputMode = copy.input_mode ?? meta.input_mode ?? "unknown";
  const styleLabel = copy.style_label ?? fallbackStyleLabel;

  return (
    <section className="mt-8 rounded-lg bg-white p-6 shadow">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">规则版文案生成</h2>
          <p className="text-sm text-gray-500">基于存档竞品结果生成更像 Amazon listing 的标题、Bullet、描述段和差异化备注。</p>
        </div>
        <div className="flex flex-col gap-3 md:flex-row md:items-center">
          <label className="text-sm text-gray-600">
            文案风格
            <select
              value={selectedStyle}
              onChange={(event) => onStyleChange(event.target.value)}
              className="ml-2 rounded-md border border-gray-300 px-3 py-2 text-sm"
            >
              {STYLE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
          <button
            onClick={onGenerate}
            disabled={loading}
            className="rounded-md bg-slate-900 px-4 py-2 text-white hover:bg-slate-800 disabled:opacity-50"
          >
            {loading ? "生成中..." : "生成规则文案"}
          </button>
        </div>
      </div>

      {error && (
        <div className="mt-4 rounded-md border border-amber-200 bg-amber-50 p-4 text-amber-900">
          <div className="font-medium">{error.message}</div>
          {error.code && <div className="mt-1 text-sm">错误代码：{error.code}</div>}
        </div>
      )}

      {copyResult && (
        <div className="mt-6 space-y-5">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
            <div>
              <div className="flex flex-wrap items-center gap-3">
                <div className="text-xs uppercase tracking-wide text-gray-400">Amazon 主标题</div>
                <span className="inline-flex rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-700">
                  {styleLabel} / {INPUT_MODE_LABELS[inputMode] ?? inputMode}
                </span>
              </div>
              <div className="mt-1 text-xl font-semibold text-gray-900">{amazonTitle || "暂无可展示标题"}</div>
            </div>
            <div className="flex flex-col gap-2 sm:flex-row lg:flex-col">
              <button
                type="button"
                onClick={onCopyText}
                className="rounded-md border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                复制文案文本
              </button>
              <button
                type="button"
                onClick={onDownloadJson}
                className="rounded-md border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                下载文案 JSON
              </button>
            </div>
          </div>

          <div>
            <div className="text-xs uppercase tracking-wide text-gray-400">标题候选</div>
            <div className="mt-2 grid gap-3 lg:grid-cols-2">
              {normalizedTitleOptions.map((title, index) => (
                <div key={index} className="rounded-lg border border-gray-200 bg-gray-50 p-3 text-sm text-gray-700">
                  <div className="text-xs text-gray-400">方案 {index + 1}</div>
                  <div className="mt-1 font-medium text-gray-900">{title}</div>
                </div>
              ))}
            </div>
          </div>

          <div>
            <div className="text-xs uppercase tracking-wide text-gray-400">首屏 Hook</div>
            <p className="mt-1 text-gray-700">{heroHook || "当前返回结果未提供首屏 Hook。"}</p>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div>
              <div className="text-xs uppercase tracking-wide text-gray-400">目标人群</div>
              <p className="mt-1 text-gray-700">{targetAudience || "当前返回结果未提供目标人群描述。"}</p>
            </div>
            <div>
              <div className="text-xs uppercase tracking-wide text-gray-400">文案定位</div>
              <p className="mt-1 text-gray-700">{positioning || "当前返回结果未提供文案定位。"}</p>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div>
              <div className="text-xs uppercase tracking-wide text-gray-400">卖点角度</div>
              <ul className="mt-2 space-y-2 text-gray-700">
                {keyAngles.map((angle, index) => (
                  <li key={index}>{index + 1}. {angle}</li>
                ))}
              </ul>
            </div>

            <div>
              <div className="text-xs uppercase tracking-wide text-gray-400">信任证明</div>
              <ul className="mt-2 space-y-2 text-gray-700">
                {proofPoints.map((point, index) => (
                  <li key={index}>{index + 1}. {point}</li>
                ))}
              </ul>
            </div>
          </div>

          <div>
            <div className="text-xs uppercase tracking-wide text-gray-400">Amazon Bullet 结构</div>
            <ul className="mt-2 space-y-3 text-gray-700">
              {bullets.map((bullet, index) => (
                <li key={index} className="rounded-md border border-gray-200 p-4">
                  <div className="font-semibold text-gray-900">{index + 1}. {bullet.heading}</div>
                  <div className="mt-2">{bullet.body}</div>
                  {(isText(bullet.proofHint) || isText(bullet.scenario)) && (
                    <div className="mt-3 grid gap-2 text-sm text-slate-600 md:grid-cols-2">
                      {isText(bullet.proofHint) && (
                        <div className="rounded-md bg-slate-50 px-3 py-2">
                          <div className="text-xs uppercase tracking-wide text-slate-400">证明/提示</div>
                          <div className="mt-1">{bullet.proofHint}</div>
                        </div>
                      )}
                      {isText(bullet.scenario) && (
                        <div className="rounded-md bg-slate-50 px-3 py-2">
                          <div className="text-xs uppercase tracking-wide text-slate-400">建议场景</div>
                          <div className="mt-1">{bullet.scenario}</div>
                        </div>
                      )}
                    </div>
                  )}
                </li>
              ))}
            </ul>
          </div>

          <div>
            <div className="text-xs uppercase tracking-wide text-gray-400">Listing 描述段</div>
            <p className="mt-1 text-gray-700">{descriptionParagraph || "当前返回结果未提供描述段。"}</p>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div>
              <div className="text-xs uppercase tracking-wide text-gray-400">差异化备注</div>
              <ul className="mt-2 space-y-2 text-gray-700">
                {differentiationNotes.map((note, index) => (
                  <li key={index}>{index + 1}. {note}</li>
                ))}
              </ul>
            </div>
            <div>
              <div className="text-xs uppercase tracking-wide text-gray-400">搜索词种子</div>
              <div className="mt-2 flex flex-wrap gap-2">
                {searchTermSeeds.map((seed, index) => (
                  <span key={index} className="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-700">
                    {seed}
                  </span>
                ))}
              </div>
            </div>
          </div>

          <div>
            <div className="text-xs uppercase tracking-wide text-gray-400">收口 CTA</div>
            <p className="mt-1 text-gray-700">{cta || "当前返回结果未提供 CTA。"}</p>
          </div>

          <div className="space-y-1 border-t pt-4 text-sm text-gray-500">
            <div>生成模式：{meta.mode ?? "template"}</div>
            <div>风格：{meta.style ?? copy.style ?? selectedStyle}</div>
            <div>输入模式：{INPUT_MODE_LABELS[meta.input_mode ?? inputMode] ?? meta.input_mode ?? inputMode}</div>
            <div>来源文件：{meta.source_listings_file ?? "未提供"}</div>
            <div>导出文件：{meta.output_file ?? "未提供"}</div>
          </div>
        </div>
      )}
    </section>
  );
}

export default CopyPanel;
