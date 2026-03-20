function ProductCard({ competitor, badgeText, badgeClassName = "bg-slate-900 text-white" }) {
  return (
    <div className="bg-white rounded-lg shadow overflow-hidden hover-card">
      <div className="p-4">
        <div className="flex items-start gap-4">
          <img
            src={competitor.image_url}
            alt={competitor.title}
            className="w-24 h-24 object-contain bg-gray-100 rounded"
            onError={(event) => {
              event.target.src = "https://via.placeholder.com/150x150?text=No+Image";
            }}
          />
          <div className="flex-1">
            {badgeText && (
              <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${badgeClassName}`}>
                {badgeText}
              </span>
            )}
            <h3 className="mt-2 font-medium text-gray-900 mb-1 line-clamp-2">{competitor.title}</h3>
            <div className="text-lg font-bold text-blue-600">{competitor.price}</div>
            <div className="flex items-center mt-1">
              <span className="text-yellow-500 mr-1">★</span>
              <span className="text-gray-600">{competitor.rating}</span>
              <span className="mx-2">•</span>
              <span className="text-gray-600">{competitor.review_count} reviews</span>
            </div>
          </div>
        </div>

        <div className="mt-4">
          <h4 className="font-medium text-gray-900 mb-2">产品特点</h4>
          <ul className="space-y-1">
            {competitor.features.slice(0, 3).map((feature, index) => (
              <li key={index} className="text-sm text-gray-600 flex items-start">
                <span className="mr-2">•</span>
                {feature}
              </li>
            ))}
          </ul>
        </div>

        <div className="mt-4">
          <a
            href={competitor.product_url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-blue-600 hover:text-blue-800 text-sm font-medium"
          >
            查看详情 →
          </a>
        </div>
      </div>
    </div>
  );
}

function CompetitorGrid({
  inputMode,
  targetProduct,
  competitors,
  visibleCount,
  onLoadMore,
}) {
  const visibleCompetitors = competitors.slice(0, visibleCount);
  const hasMore = visibleCompetitors.length < competitors.length;
  const sectionTitle = inputMode === "asin" ? "同类型竞品" : "关键词竞品";
  const totalVisibleBase = competitors.length > 0 ? competitors.length : (targetProduct ? 1 : 0);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-xl font-semibold text-gray-900">
          {inputMode === "asin" ? "ASIN 单品分析" : "关键词竞品分析"}
        </h2>
        <span className="text-sm text-gray-500">
          当前展示 {visibleCompetitors.length} / {totalVisibleBase}
        </span>
      </div>

      {inputMode === "asin" && targetProduct && (
        <div className="mb-8">
          <div className="mb-3 text-sm font-medium text-slate-700">目标单品</div>
          <ProductCard
            competitor={targetProduct}
            badgeText="目标 ASIN"
            badgeClassName="bg-emerald-100 text-emerald-800"
          />
        </div>
      )}

      <div>
        <div className="mb-3 flex items-center justify-between">
          <div className="text-sm font-medium text-slate-700">
            {sectionTitle} Top{visibleCompetitors.length}
          </div>
          {inputMode === "asin" && (
            <div className="text-xs text-gray-500">
              已自动剔除目标单品，下面只展示同类竞品
            </div>
          )}
        </div>
        {visibleCompetitors.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {visibleCompetitors.map((competitor, index) => (
              <ProductCard
                key={`${competitor.product_url}-${index}`}
                competitor={competitor}
                badgeText={`竞品 ${index + 1}`}
                badgeClassName="bg-slate-100 text-slate-700"
              />
            ))}
          </div>
        ) : (
          <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-5 text-sm text-slate-600">
            已抓到目标单品，但当前没有拿到足够的同类竞品。可以稍后重试，或者我继续把 ASIN 相似品召回逻辑再往狠里调。
          </div>
        )}
      </div>

      {hasMore && (
        <div className="mt-6 flex justify-center">
          <button
            type="button"
            onClick={onLoadMore}
            className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            加载更多（{visibleCompetitors.length} / {competitors.length}）
          </button>
        </div>
      )}
    </div>
  );
}

export default CompetitorGrid;
