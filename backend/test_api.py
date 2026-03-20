"""
测试Scraper API连接
"""
import httpx
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

SCRAPER_API_KEY = os.getenv("SCRAPER_API_KEY")
SCRAPER_API_URL = "https://api.scraperapi.com/"

async def test_api_connection():
    """测试API连接"""
    if not SCRAPER_API_KEY:
        print("错误: SCRAPER_API_KEY未设置")
        return
    
    print("正在测试API连接...")
    
    # 构建测试请求参数
    params = {
        "api_key": SCRAPER_API_KEY,
        "url": "https://www.amazon.com/s?k=laptop",
        "render": "true",
        "autoparse": "true"
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            print(f"发送请求到: {SCRAPER_API_URL}")
            print(f"参数: {params}")
            
            response = await client.get(SCRAPER_API_URL, params=params)
            
            print(f"响应状态码: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                if "error" in data:
                    print(f"API返回错误: {data['error']}")
                    return
                
                print("API连接成功!")
                
                # 检查返回的数据结构
                print(f"返回的数据类型: {type(data)}")
                
                if isinstance(data, dict):
                    print(f"数据键: {list(data.keys())}")
                    
                    # 兼容两种字段名：results / search_results
                    results = data.get("results") or data.get("search_results")
                    if results is not None:
                        print(f"找到 {len(results)} 个搜索结果")
                        
                        # 显示第一个结果的键
                        if results:
                            print(f"第一个结果的键: {list(results[0].keys()) if isinstance(results[0], dict) else 'Not a dict'}")
                    else:
                        print("警告: 未找到 'results' 或 'search_results' 字段")
                        print("数据预览:", str(data)[:500])
                else:
                    print("返回的数据不是字典格式")
            else:
                print(f"HTTP错误: {response.text}")
                
    except Exception as e:
        print(f"请求过程中发生错误: {str(e)}")

if __name__ == "__main__":
    asyncio.run(test_api_connection())
