import os
import json
from typing import Union, Any
import csv
from datetime import datetime, timedelta
import random
import openai
from dotenv import load_dotenv
import argparse

load_dotenv()


client = openai.OpenAI(base_url="https://api.deepseek.com", api_key=os.getenv("DEEPSEEK_API_KEY"))


def generate_random_date(days_ago):
    """
    Generate a random date within the last N days.
    Args:
        days_ago (int): Number of days ago to start from (end date is today)
    Returns:
        datetime: A random date within the specified range
    """
    random_days = random.randint(0, days_ago)
    random_date = datetime.now() - timedelta(days=random_days)
    
    return random_date


def read_csv_data(csv_path):
    """
    Read CSV file and extract product information.
    Args:
        csv_path (str): Path to the CSV file
    Returns:
        list: List of dictionaries containing handle_name, painting_title, painting_description
    """
    products = []
    with open(csv_path, newline='', encoding='utf-8') as csvfile:
        reader = csv.reader(csvfile)
        header = next(reader, None)  # Skip header
        
        for row in reader:
            if not row or len(row) < 3 or not row[0] or not row[2]:
                continue
                
            product = {
                'handle_name': row[0],
                'painting_title': row[1] if len(row) > 1 else '',
                'painting_description': row[2]
            }
            products.append(product)
    
    return products


def generate_painting_review_json(painting_title, painting_description=None, review_count=10, days_ago=7, style=None):
    """
    Generate a review for a painting using OpenAI's Chat API, expecting a JSON object with name, comment, and rating.
    Args:
        painting_title (str): The title of the painting.
        painting_description (str, optional): A description of the painting.
        review_count (int): Number of reviews to generate.
        days_ago (int): Number of days ago for random date generation.
        style (str, optional): The style or tone of the review (e.g., 'formal', 'casual').
    Returns:
        dict: The generated review as a JSON object.
    """
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {
                "role": "system", 
                "content": "You are a customer who purchased Paintings on the Zenarart website and now need to review these products."
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": f"""你需要根据提供的商品标题和内容，模拟欧美用户用英语生成评论内容，为每个商品生成{review_count}个评论及评分。

以下是41个商品的标题和内容：
<商品信息>
{painting_title}: {painting_description}
</商品信息>

评论内容要求如下：
1. 评论内容有4种类型，每种类型占比均为25%。
   - 第一类为简单评论，不超过5个单词，表达对商品的感知，如"very good""i like it"。
   - 第二类为用户主观感受，侧重述说自己的喜欢程度，5到15个单词之间。
   - 第三类为对商品内容的评价，从艺术鉴赏的角度说明对画的喜爱，10到20个单词之间。
   - 第四类为谈应用场景，结合星座命运等，说明挂上画以后开始变得顺利，15到30个单词之间。
   - 除第一类评论内容外不允许出现重复，要根据商品信息生成对应评论。

2. 虚拟的用户名称需符合网络习惯，分布如下：
   - 25%是纯英文名字。
   - 50%是英文+数字。
   - 25%是互联网的组词方式。
   - 姓名不允许出现重复。

3. 评分对应前边的评论，范围在2 - 5之间，5分是最好，2分是不太满意，具体占比为：
   - 2分占5%。
   - 3分占15%。
   - 4分占30%。
   - 5分占50%。
   - 评论内容必须与评分对应，不能出现评分低但评论内容是好评的情况。

请以JSON对象的格式输出结果，第一列是用户名，第二列是评论内容，第三列是评分，参考样式如下：
[{{
"name": "RandomUser",
"comment": "I had an amazing experience buying a painting from the Zenarart website. The quality of the painting was top - notch and the delivery was very fast.",
"rating": 5
}}]
"""
                    }
                ]
            }
        ],
        max_tokens=8000,
        stream=False,
        temperature=0.8
    )

    review_list: list[dict[str, Union[str, Any]]] = []
    try:
        choice = response.choices[0]
        # 调试断点：打印响应内容
        print("=== DEBUG: API Response ===")
        print(f"Response: {response}")
        print(f"Choice: {choice}")
        print(f"Content: {choice.message.content}")
        print("=== END DEBUG ===")
        
        content = choice.message.content
        b = content.split('[')[1].split(']')[0]
        c = '[' + b + ']'
        data = json.loads(c)
    except Exception as e:
        print(f"=== DEBUG: Exception ===")
        print(f"Error: {e}")
        print(f"Content type: {type(choice.message.content)}")
        print(f"Content: {choice.message.content}")
        print("=== END DEBUG ===")
        return review_list
    else:
        return format_reviews_for_csv(data, painting_title, days_ago)


def format_reviews_for_csv(review_data, product_handle, days_ago=7):
    """
    Format review data for CSV output.
    Args:
        review_data (list): List of review dictionaries from API
        product_handle (str): Product handle/name
        days_ago (int): Number of days ago for random date generation
    Returns:
        list: Formatted review list for CSV
    """
    review_list = []
    for d in review_data:
        random_date = generate_random_date(days_ago)
        review_list.append({
            'product_handle*': product_handle,
            'author*': d['name'],
            'content': d['comment'],
            'rating*': d['rating'],
            'author_country': 'US',
            'commented_at*': random_date.strftime("%m/%d/%Y"),
            'verify_purchase': 'yes',
            'title': '',
            'author_email': '',
            'reply': '',
            'reply_at': ''
        })
    return review_list


def parse_arguments():
    """
    Parse command line arguments.
    Returns:
        argparse.Namespace: Parsed arguments
    """
    parser = argparse.ArgumentParser(description='Generate reviews for Zenarart products')
    parser.add_argument('--input_path', 
                       default='/Users/yun/Downloads/zenarart_product_info.csv',
                       help='Path to input CSV file (default: /Users/yun/Downloads/zenarart_product_info.csv)')
    parser.add_argument('--output_path', 
                       default='/Users/yun/Downloads/',
                       help='Output directory path (default: /Users/yun/Downloads/)')
    parser.add_argument('--days_ago', 
                       type=int, 
                       default=7,
                       help='Number of days ago for random date generation (default: 7)')
    parser.add_argument('--review_count', 
                       type=int, 
                       default=10,
                       help='Number of reviews to generate per product (default: 10)')
    
    return parser.parse_args()


def write_reviews_to_csv(reviews, output_csv_path):
    """
    Write reviews to CSV file.
    Args:
        reviews (list): List of review dictionaries to write
        output_csv_path (str): Path to output CSV file
    """
    fieldnames = [
        "product_handle*", "author*", "content", "rating*", 
        "author_country", "commented_at*", "verify_purchase", 
        "title", "author_email", "reply", "reply_at"
    ]
    
    with open(output_csv_path, 'a', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        # Write header if file is empty
        if csvfile.tell() == 0:
            writer.writeheader()
        
        # Write review data
        writer.writerows(reviews)


def process_products_and_generate_reviews(csv_path, output_csv_path, days_ago=7, review_count=10):
    """
    Main function to process products and generate reviews.
    Args:
        csv_path (str): Path to input CSV file with product information
        output_csv_path (str): Path to output CSV file for reviews
        days_ago (int): Number of days ago for random date generation
        review_count (int): Number of reviews to generate per product
    """
    # Read CSV data
    products = read_csv_data(csv_path)
    
    # Process each product
    for product in products:
        painting_title = product['handle_name']
        painting_description = product['painting_description']
        reviews = generate_painting_review_json(painting_title, painting_description, review_count, days_ago)
        # pprint.pprint(reviews)
        
        # Write reviews to output CSV
        write_reviews_to_csv(reviews, output_csv_path)


if __name__ == "__main__":
    # Parse command line arguments
    args = parse_arguments()
    
    # Generate output path with date suffix
    current_date = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_csv_path = os.path.join(args.output_path, f"zenarart_reviews_output_{current_date}.csv")
    
    # Process products and generate reviews
    process_products_and_generate_reviews(args.input_path, output_csv_path, args.days_ago, args.review_count)