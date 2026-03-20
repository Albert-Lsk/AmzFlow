"""
scraper.py - 处理与Scraper API的交互
用于抓取亚马逊竞品数据
"""
import httpx
import asyncio
from typing import List, Optional
from exceptions import ScraperConfigError, ScraperRequestError, ScraperResponseError
from models import Competitor
import os
from dotenv import load_dotenv

load_dotenv()

SCRAPER_API_URL = "https://api.scraperapi.com/"


def _get_scraper_api_key() -> str:
    api_key = os.getenv("SCRAPER_API_KEY")
    if not api_key:
        raise ScraperConfigError("SCRAPER_API_KEY未在环境变量中设置")
    return api_key

async def scrape_amazon_competitors(keyword: str, num_competitors: int = 3) -> List[Competitor]:
    """
    通过Scraper API抓取亚马逊竞品数据
    
    Args:
        keyword: 搜索关键词
        num_competitors: 需要返回的竞品数量，默认为3
    
    Returns:
        包含竞品数据的Competitor对象列表
    """
    scraper_api_key = _get_scraper_api_key()
    
    # 构建Scraper API请求参数
    params = {
        "api_key": scraper_api_key,
        "url": f"https://www.amazon.com/s?k={keyword}",
        "render": "true",  # 启用JavaScript渲染
        "autoparse": "true"  # 自动解析结构化数据
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(SCRAPER_API_URL, params=params)
            
            if response.status_code != 200:
                raise ScraperRequestError(f"Scraper API请求失败，状态码: {response.status_code}")
            
            data = response.json()
            
            # 检查是否有错误
            if "error" in data:
                raise ScraperResponseError(f"Scraper API返回错误: {data['error']}")
            
            # 解析返回的数据 - Scraper API的Amazon结构化数据字段
            competitors = []
            search_results = data.get("results") or data.get("search_results") or []
            
            # 只取前num_competitors个产品
            for i, result in enumerate(search_results[:num_competitors]):
                # 提取产品信息 - 使用Scraper API的实际字段名
                title = result.get("name", result.get("title", "N/A"))  # Scraper API使用name字段
                price = result.get("price", "N/A")
                rating = result.get("stars", "N/A")  # 从测试输出看，评分是stars字段
                review_count = result.get("total_reviews", "N/A")  # 评论数是total_reviews字段
                image_url = result.get("image", "N/A") or result.get("thumbnail", "N/A")  # 图片URL
                product_url = f"https://www.amazon.com/dp/{result.get('asin', '')}"  # 构建产品URL
                description = result.get("description", "N/A")
                features = result.get("features", []) or [result.get("purchase_history_message", "")]  # features或从其他字段获取
                features = [f for f in features if f]
                
                # 从其他可能的字段获取额外信息
                if not rating or rating == "N/A":
                    rating = result.get("rating", {}).get("value", "N/A") if isinstance(result.get("rating"), dict) else result.get("rating", "N/A")
                if not review_count or review_count == "N/A":
                    review_count = result.get("rating", {}).get("count", "N/A") if isinstance(result.get("rating"), dict) else result.get("review_count", "N/A")
                
                # 创建Competitor对象
                competitor = Competitor(
                    id=i+1,
                    title=title,
                    price=price,
                    rating=str(rating),
                    review_count=str(review_count),
                    image_url=image_url,
                    product_url=product_url,
                    description=description,
                    features=features
                )
                
                competitors.append(competitor)
            
            return competitors
            
    except httpx.RequestError as e:
        raise ScraperRequestError(f"请求Scraper API时发生错误: {str(e)}") from e
    except Exception as e:
        if isinstance(e, (ScraperConfigError, ScraperRequestError, ScraperResponseError)):
            raise
        raise ScraperResponseError(f"处理Scraper API响应时发生错误: {str(e)}") from e


async def scrape_single_product(asin: str) -> Optional[Competitor]:
    """
    通过ASIN抓取单个产品的详细信息
    """
    scraper_api_key = _get_scraper_api_key()
    
    # 构建产品页面的URL
    product_url = f"https://www.amazon.com/dp/{asin}"
    
    params = {
        "api_key": scraper_api_key,
        "url": product_url,
        "render": "true",
        "autoparse": "true"
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(SCRAPER_API_URL, params=params)
            
            if response.status_code != 200:
                print(f"获取单个产品失败，状态码: {response.status_code}")
                return None
            
            data = response.json()
            
            if "error" in data:
                print(f"获取单个产品时出现错误: {data['error']}")
                return None
            
            # 提取产品信息 - 使用Scraper API的实际字段名
            title = data.get("name", data.get("title", "N/A"))  # Scraper API使用name字段
            price = data.get("price", "N/A")
            rating = data.get("stars", "N/A")  # 评分字段
            review_count = data.get("total_reviews", "N/A")  # 评论数字段
            image_url = data.get("image", "N/A") or data.get("thumbnail", "N/A")  # 图片URL
            description = data.get("description", "N/A")
            features = data.get("features", []) or [data.get("purchase_history_message", "")]  # features或从其他字段获取
            features = [f for f in features if f]
            
            # 从其他可能的字段获取额外信息
            if not rating or rating == "N/A":
                rating = data.get("rating", {}).get("value", "N/A") if isinstance(data.get("rating"), dict) else data.get("rating", "N/A")
            if not review_count or review_count == "N/A":
                review_count = data.get("rating", {}).get("count", "N/A") if isinstance(data.get("rating"), dict) else data.get("review_count", "N/A")
            
            # 创建Competitor对象
            competitor = Competitor(
                id=1,
                title=title,
                price=price,
                rating=str(rating),
                review_count=str(review_count),
                image_url=image_url,
                product_url=product_url,
                description=description,
                features=features
            )
            
            return competitor
            
    except httpx.RequestError as e:
        print(f"请求产品信息时发生错误: {str(e)}")
        return None
    except Exception as e:
        print(f"处理产品信息响应时发生错误: {str(e)}")
        return None


# 用于测试的函数
async def test_scraper():
    """测试scraper功能"""
    try:
        print("开始测试scraper功能...")
        competitors = await scrape_amazon_competitors("laptop", 3)
        print(f"获取到 {len(competitors)} 个竞品")
        for i, comp in enumerate(competitors, 1):
            print(f"竞品 {i}:")
            print(f"  标题: {comp.title[:50]}...")
            print(f"  价格: {comp.price}")
            print(f"  评分: {comp.rating}")
            print(f"  评论数: {comp.review_count}")
            print(f"  特点: {comp.features[:3]}")  # 显示前3个特点
            print()
    except Exception as e:
        print(f"测试失败: {str(e)}")

if __name__ == "__main__":
    asyncio.run(test_scraper())
