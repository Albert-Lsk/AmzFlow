import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import App from "./App";
import {
  fetchCompetitors,
  fetchHistoryRecord,
  fetchSearchHistory,
  generateImageBrief,
  generateRuleCopy,
} from "./services/api";

jest.mock("./services/api", () => ({
  fetchCompetitors: jest.fn(),
  generateRuleCopy: jest.fn(),
  fetchSearchHistory: jest.fn(),
  fetchHistoryRecord: jest.fn(),
  generateImageBrief: jest.fn(),
}));

function buildCompetitor(id, title, asin) {
  return {
    id,
    title,
    price: `$${id}9.99`,
    rating: "4.7",
    review_count: `${id}20`,
    image_url: "https://example.com/image.jpg",
    product_url: `https://www.amazon.com/dp/${asin}`,
    description: "desc",
    features: [`Feature ${id}A`, `Feature ${id}B`],
  };
}

describe("App", () => {
  let consoleErrorSpy;

  beforeEach(() => {
    fetchCompetitors.mockReset();
    generateRuleCopy.mockReset();
    fetchSearchHistory.mockReset();
    fetchHistoryRecord.mockReset();
    generateImageBrief.mockReset();
    fetchSearchHistory.mockResolvedValue({ items: [] });
    consoleErrorSpy = jest.spyOn(console, "error").mockImplementation(() => {});
    window.URL.createObjectURL = jest.fn(() => "blob:test");
    window.URL.revokeObjectURL = jest.fn();
  });

  afterEach(() => {
    consoleErrorSpy.mockRestore();
  });

  test("renders app title", async () => {
    render(<App />);
    expect(screen.getByText("AmzFlow")).toBeInTheDocument();
    await waitFor(() => {
      expect(fetchSearchHistory).toHaveBeenCalled();
    });
  });

  test("shows validation message when keyword is empty", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "搜索竞品" }));
    expect(await screen.findByText("请输入搜索关键词")).toBeInTheDocument();
  });

  test("renders keyword competitors and supports load more", async () => {
    fetchCompetitors.mockResolvedValueOnce({
      input_mode: "keyword",
      target_product: null,
      competitors: [
        buildCompetitor(1, "Keyword Product 1", "B0AAAAAA11"),
        buildCompetitor(2, "Keyword Product 2", "B0AAAAAA22"),
        buildCompetitor(3, "Keyword Product 3", "B0AAAAAA33"),
        buildCompetitor(4, "Keyword Product 4", "B0AAAAAA44"),
      ],
      meta: {
        keyword: "laptop",
        saved_at: "2026-03-19T14:00:00+00:00",
        record_id: "20260319T140000Z_laptop",
        input_mode: "keyword",
        target_asin: null,
        total_competitors: 4,
        num_competitors: 4,
        listings_file: "data/listings/20260319T140000Z_laptop.json",
        output_file: "data/outputs/20260319T140000Z_laptop.json",
      },
    });

    render(<App />);
    fireEvent.change(screen.getByPlaceholderText("输入关键词或 ASIN，如：laptop / B0CXXXNXTT"), {
      target: { value: "laptop" },
    });
    fireEvent.click(screen.getByRole("button", { name: "搜索竞品" }));

    await waitFor(() => {
      expect(screen.getByText("关键词竞品分析")).toBeInTheDocument();
    });
    expect(screen.getByText("输入模式：关键词类目")).toBeInTheDocument();
    expect(screen.getByText("当前展示 3 / 4")).toBeInTheDocument();
    expect(screen.queryByText("Keyword Product 4")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "加载更多（3 / 4）" }));

    expect(await screen.findByText("Keyword Product 4")).toBeInTheDocument();
    expect(screen.getByText("当前展示 4 / 4")).toBeInTheDocument();
  });

  test("renders asin target product and competitor zone", async () => {
    fetchCompetitors.mockResolvedValueOnce({
      input_mode: "asin",
      target_product: buildCompetitor(1, "Target Product", "B0CXXXNXTT"),
      competitors: [
        buildCompetitor(2, "Competitor Product 1", "B0AAAAAA11"),
        buildCompetitor(3, "Competitor Product 2", "B0BBBBBB22"),
        buildCompetitor(4, "Competitor Product 3", "B0CCCCCC33"),
        buildCompetitor(5, "Competitor Product 4", "B0DDDDDD44"),
      ],
      meta: {
        keyword: "B0CXXXNXTT",
        saved_at: "2026-03-19T14:00:00+00:00",
        record_id: "20260319T140000Z_b0cxxxnxtt",
        input_mode: "asin",
        target_asin: "B0CXXXNXTT",
        total_competitors: 4,
        num_competitors: 4,
        listings_file: "data/listings/20260319T140000Z_b0cxxxnxtt.json",
        output_file: "data/outputs/20260319T140000Z_b0cxxxnxtt.json",
      },
    });

    render(<App />);
    fireEvent.change(screen.getByPlaceholderText("输入关键词或 ASIN，如：laptop / B0CXXXNXTT"), {
      target: { value: "B0CXXXNXTT" },
    });
    fireEvent.click(screen.getByRole("button", { name: "搜索竞品" }));

    await screen.findByText("ASIN 单品分析");
    expect(screen.getByText("目标单品")).toBeInTheDocument();
    expect(screen.getByText("Target Product")).toBeInTheDocument();
    expect(screen.getByText("已自动剔除目标单品，下面只展示同类竞品")).toBeInTheDocument();
    expect(screen.getByText("目标 ASIN：B0CXXXNXTT")).toBeInTheDocument();
    expect(screen.queryByText("Competitor Product 4")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "加载更多（3 / 4）" }));
    expect(await screen.findByText("Competitor Product 4")).toBeInTheDocument();
  });

  test("renders generated rule copy", async () => {
    fetchCompetitors.mockResolvedValueOnce({
      input_mode: "keyword",
      target_product: null,
      competitors: [buildCompetitor(1, "Demo Product", "TESTASIN")],
      meta: {
        keyword: "laptop",
        saved_at: "2026-03-19T14:00:00+00:00",
        record_id: "20260319T140000Z_laptop",
        input_mode: "keyword",
        target_asin: null,
        total_competitors: 1,
        num_competitors: 1,
        listings_file: "data/listings/20260319T140000Z_laptop.json",
        output_file: "data/outputs/20260319T140000Z_laptop.json",
      },
    });
    generateRuleCopy.mockResolvedValueOnce({
      copy: {
        style: "balanced",
        style_label: "平衡转化",
        input_mode: "keyword_cluster",
        amazon_title: "Laptop：Feature A，把 Feature B 说清楚",
        title_options: [
          "Laptop：Feature A，把 Feature B 说清楚",
          "Laptop：Feature A，先讲价值再讲细节",
          "Laptop：围绕 Feature A 做转化标题",
          "Laptop：把场景和结构一起讲透",
        ],
        hero_hook: "围绕 Feature A 和 Feature B 组织卖点。",
        target_audience: "适合在意效率的用户。",
        positioning: "按类目竞争方式写。",
        key_angles: ["angle1", "angle2", "angle3"],
        bullets: [
          { heading: "核心收益", body: "bullet1", proof_hint: "proof1", scenario: "首屏" },
          { heading: "体验细节", body: "bullet2", proof_hint: "proof2", scenario: "场景页" },
          { heading: "场景适配", body: "bullet3", proof_hint: "proof3", scenario: "详情页中段" },
          { heading: "信任证明", body: "bullet4", proof_hint: "proof4", scenario: "评价区上方" },
          { heading: "下单推动", body: "bullet5", proof_hint: "proof5", scenario: "尾屏" },
        ],
        description_paragraph: "desc",
        search_term_seeds: ["seed1", "seed2"],
        differentiation_notes: ["note1", "note2"],
        proof_points: ["proof1", "proof2"],
        cta: "cta",
      },
      meta: {
        mode: "template",
        style: "balanced",
        input_mode: "keyword_cluster",
        source_listings_file: "data/listings/20260319T140000Z_laptop.json",
        output_file: "data/outputs/20260319T140000Z_laptop-copy.json",
      },
    });

    render(<App />);
    fireEvent.change(screen.getByPlaceholderText("输入关键词或 ASIN，如：laptop / B0CXXXNXTT"), {
      target: { value: "laptop" },
    });
    fireEvent.click(screen.getByRole("button", { name: "搜索竞品" }));

    await screen.findByText("Demo Product");
    fireEvent.change(screen.getByDisplayValue("平衡转化"), {
      target: { value: "balanced" },
    });
    fireEvent.click(screen.getByRole("button", { name: "生成规则文案" }));

    expect(await screen.findAllByText("Laptop：Feature A，把 Feature B 说清楚")).toHaveLength(2);
    expect(generateRuleCopy).toHaveBeenCalledWith("20260319T140000Z_laptop", "balanced");
    expect(screen.getByText("方案 4")).toBeInTheDocument();
    expect(screen.getByText("Listing 描述段")).toBeInTheDocument();
    expect(screen.getByText("差异化备注")).toBeInTheDocument();
    expect(screen.getByText("搜索词种子")).toBeInTheDocument();
    expect(screen.getAllByText("建议场景").length).toBeGreaterThan(0);
    expect(screen.getByText("导出文件：data/outputs/20260319T140000Z_laptop-copy.json")).toBeInTheDocument();
  });

  test("renders legacy copy response without crashing", async () => {
    fetchCompetitors.mockResolvedValueOnce({
      input_mode: "keyword",
      target_product: null,
      competitors: [buildCompetitor(1, "Legacy Product", "TESTASIN")],
      meta: {
        keyword: "laptop",
        saved_at: "2026-03-19T14:00:00+00:00",
        record_id: "20260319T140000Z_laptop",
        input_mode: "keyword",
        target_asin: null,
        total_competitors: 1,
        num_competitors: 1,
        listings_file: "data/listings/20260319T140000Z_laptop.json",
        output_file: "data/outputs/20260319T140000Z_laptop.json",
      },
    });
    generateRuleCopy.mockResolvedValueOnce({
      copy: {
        style: "balanced",
        suggested_title: "Legacy Laptop Title",
        bullets: ["legacy bullet 1", "legacy bullet 2"],
        description: "legacy description",
        core_benefits: ["legacy angle"],
      },
      meta: {
        mode: "template",
        style: "balanced",
        source_listings_file: "data/listings/20260319T140000Z_laptop.json",
      },
    });

    render(<App />);
    fireEvent.change(screen.getByPlaceholderText("输入关键词或 ASIN，如：laptop / B0CXXXNXTT"), {
      target: { value: "laptop" },
    });
    fireEvent.click(screen.getByRole("button", { name: "搜索竞品" }));

    await screen.findByText("Legacy Product");
    fireEvent.click(screen.getByRole("button", { name: "生成规则文案" }));

    expect(await screen.findAllByText("Legacy Laptop Title")).toHaveLength(2);
    expect(screen.getByText("1. 要点 1")).toBeInTheDocument();
    expect(screen.getByText("legacy bullet 1")).toBeInTheDocument();
    expect(screen.getByText("legacy description")).toBeInTheDocument();
    expect(screen.getByText("来源文件：data/listings/20260319T140000Z_laptop.json")).toBeInTheDocument();
  });

  test("loads history record into workspace", async () => {
    fetchSearchHistory.mockResolvedValueOnce({
      items: [
        {
          record_id: "demo-record",
          keyword: "desk lamp",
          saved_at: "2026-03-27T10:00:00+00:00",
          input_mode: "keyword",
          target_asin: null,
          total_competitors: 2,
          listings_file: "data/listings/demo-record.json",
          output_file: "data/outputs/demo-record.json",
          has_copy: true,
          copy_output_file: "data/outputs/demo-record-copy.json",
          copy_style: "balanced",
          copy_generated_at: "2026-03-27T10:05:00+00:00",
          title_preview: "Desk Lamp title",
        },
      ],
    });
    fetchHistoryRecord.mockResolvedValueOnce({
      search: {
        input_mode: "keyword",
        target_product: null,
        competitors: [
          buildCompetitor(1, "History Product 1", "B0AAAAAA11"),
          buildCompetitor(2, "History Product 2", "B0AAAAAA22"),
        ],
        meta: {
          keyword: "desk lamp",
          saved_at: "2026-03-27T10:00:00+00:00",
          record_id: "demo-record",
          input_mode: "keyword",
          target_asin: null,
          total_competitors: 2,
          num_competitors: 2,
          listings_file: "data/listings/demo-record.json",
          output_file: "data/outputs/demo-record.json",
        },
      },
      copy: {
        style: "balanced",
        amazon_title: "Desk Lamp title",
        bullets: [{ heading: "要点", body: "内容" }],
      },
      copy_meta: {
        style: "balanced",
        input_mode: "keyword_cluster",
        source_listings_file: "data/listings/demo-record.json",
        output_file: "data/outputs/demo-record-copy.json",
      },
      image_brief: null,
      image_meta: null,
    });

    render(<App />);

    expect(await screen.findByText("desk lamp")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /desk lamp/i }));

    await screen.findByText("History Product 1");
    expect(fetchHistoryRecord).toHaveBeenCalledWith("demo-record");
    expect(screen.getByDisplayValue("desk lamp")).toBeInTheDocument();
    expect(screen.getAllByText("Desk Lamp title").length).toBeGreaterThan(0);
  });
});
