function SearchForm({ keyword, loading, onKeywordChange, onSubmit }) {
  return (
    <div className="bg-white rounded-lg shadow p-6 mb-8">
      <h2 className="text-lg font-medium text-gray-900 mb-4">竞品调研</h2>
      <p className="mb-4 text-sm text-gray-500">
        支持输入关键词或 ASIN。ASIN 会单独标记目标单品，关键词会直接返回类目竞品列表。
      </p>
      <div className="flex gap-4">
        <input
          type="text"
          value={keyword}
          onChange={(event) => onKeywordChange(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              onSubmit();
            }
          }}
          placeholder="输入关键词或 ASIN，如：laptop / B0CXXXNXTT"
          className="flex-1 px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <button
          onClick={onSubmit}
          disabled={loading}
          className="px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50"
        >
          {loading ? "搜索中..." : "搜索竞品"}
        </button>
      </div>
    </div>
  );
}

export default SearchForm;
