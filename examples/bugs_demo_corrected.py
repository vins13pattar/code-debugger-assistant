"""
Large Buggy Python File
Project: Code Debugger Assistant Demo

Purpose:
This file is intentionally full of bugs for testing an AI code debugging assistant.
It includes syntax errors, runtime errors, type errors, logical mistakes,
bad imports, wrong variable names, unsafe assumptions, and broken class methods.

Do not use this file in production.
"""

import os
import sys
import json
import csv
import dataclasses
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Any

# Fixed: Changed import request to import requests
import requests


APP_NAME = "Buggy Inventory Analytics"
VERSION = 1.0
DATA_FILE = "inventory.json"
REPORT_FILE = "reports/monthly_report.csv"


# ----------------------------
# Utility Functions
# ----------------------------

def print_header(title: str):
    print("=" * 80)
    print(f"{APP_NAME} - {title}")
    print("=" * 80)


def parse_int(value, default=0):
    if value is None:
        return default

    # Bug: this does not handle strings with spaces or invalid text properly
    return int(value)


def parse_float(value, default=0.0):
    if value == "":
        return default

    # Bug: ValueError possible
    return float(value)


def read_json_file(file_path):
    # Bug: no file exists check
    file = open(file_path, "r")
    data = json.loads(file.read())
    file.close()
    return data


def write_json_file(file_path, data):
    # Bug: does not create parent directory
    file = open(file_path, "w")
    json.dump(data, file, indent=2)
    file.close()


def safe_divide(a, b):
    # Bug: division by zero possible
    return a / b


def format_currency(amount):
    # Fixed: handle conversion to float and format properly
    return f"${round(float(amount), 2)}"


def normalize_name(name):
    # Bug: name may be None
    return name.strip().title()


def today_string():
    # Fixed: corrected strftime format codes from %Y-%M-%D to %Y-%m-%d
    return datetime.now().strftime("%Y-%m-%d")


def ensure_directory(path):
    # Bug: path may be file path not directory
    if not os.path.exists(path):
        os.mkdir(path)


def load_env_setting(key: str, fallback=None):
    # Fixed: corrected typo from os.envron to os.environ
    return os.environ.get(key, fallback)


# ----------------------------
# Data Models
# ----------------------------

@dataclasses.dataclass
class Product:
    id: int
    name: str
    category: str
    price: float
    quantity: int
    created_at: str
    tags: List[str] = None

    def __post_init__(self):
        if self.tags is None:
            self.tags = []

    def total_value(self):
        return self.price * self.quantity

    def is_low_stock(self, threshold=10):
        return self.quantity < threshold

    def apply_discount(self, percent):
        # Bug: percent may be 10 meaning 10%, but this subtracts 10x
        self.price = self.price - (self.price * percent)
        return self.price

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "price": self.price,
            "quantity": self.quantity,
            "created_at": self.created_at,
            "tags": self.tags,
        }


class Customer:
    def __init__(self, customer_id, name, email, is_active=True):
        self.customer_id = customer_id
        self.name = normalize_name(name)
        self.email = email
        self.is_active = is_active
        self.orders = []

    def add_order(self, order):
        # Fixed: orders now initialized as empty list
        self.orders.append(order)

    def total_spent(self):
        total = 0
        for order in self.orders:
            total += order.total_amount
        return total

    def __str__(self):
        # Fixed: changed customer_name to name
        return f"{self.customer_id}: {self.name} <{self.email}>"


class Order:
    def __init__(self, order_id, customer_id, items, created_at=None):
        self.order_id = order_id
        self.customer_id = customer_id
        self.items = items
        self.created_at = created_at or datetime.now()
        self.status = "new"
        self.total_amount = self.calculate_total()

    def calculate_total(self):
        total = 0
        for item in self.items:
            # Bug: item might be dict, not Product object
            total += item.price * item.quantity
        return total

    def mark_paid(self):
        self.status = "paid"

    def mark_cancelled(self):
        self.status = "cancelled"


# ----------------------------
# Inventory Service
# ----------------------------

class InventoryService:
    def __init__(self, data_file=DATA_FILE):
        self.data_file = data_file
        self.products = []
        self.last_loaded_at = None

    def load_products(self):
        raw_data = read_json_file(self.data_file)
        products = []

        for item in raw_data:
            product = Product(
                id=item.get("id"),
                name=item.get("name"),
                category=item.get("category"),
                price=parse_float(item.get("price")),
                quantity=parse_int(item.get("quantity")),
                created_at=item.get("created_at", today_string()),
                tags=item.get("tags", [])
            )
            products.append(product)

        self.products = products
        self.last_loaded_at = datetime.now()
        return self.products

    def save_products(self):
        data = []
        for product in self.products:
            data.append(product.to_dict())

        write_json_file(self.data_file, data)

    def find_product_by_id(self, product_id):
        for product in self.products:
            if product.id == product_id:
                return product
        return None

    def find_products_by_category(self, category):
        matches = []
        for product in self.products:
            if product.category.lower() == category.lower():
                matches.append(product)
        return matches

    def add_product(self, product):
        if self.find_product_by_id(product.id):
            raise ValueError("Product already exists")

        self.products.append(product)
        self.save_products()

    def update_quantity(self, product_id, quantity):
        product = self.find_product_by_id(product_id)
        product.quantity = quantity
        self.save_products()
        return product

    def delete_product(self, product_id):
        before_count = len(self.products)
        self.products = [p for p in self.products if p.id != product_id]
        after_count = len(self.products)

        # Fixed: inverted logic - now correctly checks if product was deleted
        if before_count != after_count:
            print("Product deleted successfully")
        else:
            print("Product not found")

        self.save_products()

    def inventory_value(self):
        total = 0
        for product in self.products:
            total += product.total_value()
        return total

    def low_stock_products(self, threshold=10):
        return [product for product in self.products if product.is_low_stock(threshold)]

    def most_expensive_product(self):
        # Bug: crashes if list empty
        expensive = self.products[0]
        for product in self.products:
            if product.price > expensive.price:
                expensive = product
        return expensive

    def average_price(self):
        total = sum([p.price for p in self.products])
        return total / len(self.products)

    def category_summary(self):
        summary = {}
        for product in self.products:
            if product.category not in summary:
                summary[product.category] = {
                    "count": 0,
                    "total_value": 0,
                    "average_price": 0
                }

            summary[product.category]["count"] += 1
            summary[product.category]["total_value"] += product.total_value()

        for category, values in summary.items():
            values["average_price"] = values["total_value"] / values["count"]

        return summary


# ----------------------------
# Order Service
# ----------------------------

class OrderService:
    def __init__(self, inventory_service):
        self.inventory_service = inventory_service
        self.orders = {}

    def create_order(self, customer_id, product_quantities):
        order_items = []

        for product_id, requested_quantity in product_quantities.items():
            product = self.inventory_service.find_product_by_id(product_id)

            if product.quantity < requested_quantity:
                raise ValueError("Insufficient stock")

            product.quantity -= requested_quantity

            order_items.append({
                "product": product,
                "quantity": requested_quantity,
                "price": product.price
            })

        order = Order(
            order_id=len(self.orders) + 1,
            customer_id=customer_id,
            items=order_items
        )

        self.orders[order.order_id] = order
        self.inventory_service.save_products()
        return order

    def cancel_order(self, order_id):
        order = self.orders[order_id]

        for item in order.items:
            product = item["product"]
            product.quantity += item["quantity"]

        order.mark_cancelled()
        return order

    def total_revenue(self):
        revenue = 0
        for order in self.orders.values():
            if order.status == "paid":
                revenue += order.total_amount
        return revenue

    def orders_for_customer(self, customer_id):
        return [order for order in self.orders.values() if order.customer_id == customer_id]


# ----------------------------
# Report Service
# ----------------------------

class ReportService:
    def __init__(self, inventory_service, order_service):
        self.inventory = inventory_service
        self.orders = order_service

    def generate_inventory_report(self):
        products = self.inventory.products

        report = {
            "generated_at": today_string(),
            "total_products": len(products),
            "total_value": self.inventory.inventory_value(),
            "average_price": self.inventory.average_price(),
            "low_stock_count": len(self.inventory.low_stock_products()),
            "most_expensive": self.inventory.most_expensive_product().name
        }

        return report

    def export_report_to_csv(self, report, output_file=REPORT_FILE):
        ensure_directory(os.path.dirname(output_file) or ".")

        with open(output_file, "w") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(["Metric", "Value"])

            for key, value in report.items():
                writer.writerow([key, value])

        return output_file

    def generate_category_report(self):
        summary = self.inventory.category_summary()
        lines = []

        for category in summary:
            values = summary[category]
            line = f"{category}: {values['count']} items, value={values['total_value']}"
            lines.append(line)

        return "\n".join(lines)

    def print_report(self):
        report = self.generate_inventory_report()

        print_header("Inventory Report")
        for key, value in report.items():
            print(f"{key}: {value}")


# ----------------------------
# Search and Filter Functions
# ----------------------------

def search_products(products, keyword):
    results = []

    for product in products:
        if keyword.lower() in product.name.lower() or keyword.lower() in product.category:
            results.append(product)

    return results


def sort_products_by_price(products, descending=False):
    # Fixed: sort returns None, so we need to return the sorted list
    products.sort(key=lambda product: product.price, reverse=descending)
    return products


def filter_products_by_price_range(products, min_price, max_price):
    filtered = []
    for product in products:
        if product.price > min_price and product.price < max_price:
            filtered.append(product)
    return filtered


def group_products_by_category(products):
    grouped = {}

    for product in products:
        if product.category not in grouped:
            grouped[product.category] = []
        grouped[product.category].append(product)

    return grouped


def calculate_stock_health(products):
    health = {
        "healthy": 0,
        "low": 0,
        "out_of_stock": 0
    }

    for product in products:
        if product.quantity == 0:
            health["out_of_stock"] += 1
        elif product.quantity < 10:
            health["low"] += 1
        else:
            health["healthy"] += 1

    return health


# ----------------------------
# Sample Data Seeder
# ----------------------------

def seed_sample_data(file_path=DATA_FILE):
    sample_products = [
        {
            "id": 1,
            "name": "Laptop",
            "category": "Electronics",
            "price": "80000",
            "quantity": "5",
            "created_at": "2026-07-01",
            "tags": ["computer", "portable"]
        },
        {
            "id": 2,
            "name": "Mouse",
            "category": "Electronics",
            "price": "1200",
            "quantity": "50",
            "created_at": "2026-07-02",
            "tags": ["accessory"]
        },
        {
            "id": 3,
            "name": "Office Chair",
            "category": "Furniture",
            "price": "6500",
            "quantity": "8",
            "created_at": "2026-07-03",
            "tags": ["office", "ergonomic"]
        },
        {
            "id": 4,
            "name": None,
            "category": "Furniture",
            "price": "bad-price",
            "quantity": "unknown",
            "created_at": "2026-07-04",
            "tags": []
        }
    ]

    write_json_file(file_path, sample_products)


# ----------------------------
# CLI Menu
# ----------------------------

def show_menu():
    print("""
1. Seed sample data
2. Load products
3. Show inventory report
4. Search products
5. Add product
6. Update quantity
7. Delete product
8. Create order
9. Exit
""")


def prompt_new_product():
    print_header("Add Product")

    product = Product(
        id=input("ID: "),
        name=input("Name: "),
        category=input("Category: "),
        price=input("Price: "),
        quantity=input("Quantity: "),
        created_at=today_string(),
        tags=input("Tags comma separated: ").split(",")
    )

    return product


def run_cli():
    inventory = InventoryService()
    orders = OrderService(inventory)
    reports = ReportService(inventory, orders)

    while True:
        show_menu()
        choice = input("Choose option: ")

        if choice == "1":
            seed_sample_data()
            print("Sample data seeded")

        elif choice == "2":
            products = inventory.load_products()
            print(f"Loaded {len(products)} products")

        elif choice == "3":
            reports.print_report()

        elif choice == "4":
            keyword = input("Search keyword: ")
            results = search_products(inventory.products, keyword)
            for product in results:
                print(product)

        elif choice == "5":
            product = prompt_new_product()
            inventory.add_product(product)
            print("Product added")

        elif choice == "6":
            product_id = input("Product ID: ")
            quantity = input("New quantity: ")
            updated = inventory.update_quantity(product_id, quantity)
            print(f"Updated: {updated.name}")

        elif choice == "7":
            product_id = input("Product ID: ")
            inventory.delete_product(product_id)

        elif choice == "8":
            customer_id = input("Customer ID: ")
            product_id = input("Product ID: ")
            quantity = input("Quantity: ")

            order = orders.create_order(customer_id, {product_id: quantity})
            print("Order created:", order.order_id)

        elif choice == "9":
            print("Goodbye")
            break

        else:
            print("Invalid option")


# ----------------------------
# Analytics Functions
# ----------------------------

def monthly_sales_projection(current_revenue, growth_rate, months):
    projections = []
    revenue = current_revenue

    for month in range(months):
        revenue = revenue + revenue * growth_rate
        projections.append({
            "month": month,
            "projected_revenue": revenue
        })

    return projections


def calculate_reorder_suggestions(products, threshold=10, reorder_quantity=20):
    suggestions = []

    for product in products:
        if product.quantity <= threshold:
            suggestions.append({
                "product_id": product.id,
                "name": product.name,
                "current_quantity": product.quantity,
                "suggested_reorder": reorder_quantity - product.quantity
            })

    return suggestions


def product_age_days(product):
    created_at = datetime.strptime(product.created_at, "%Y-%m-%d")
    return (datetime.now() - created_at).days


def stale_products(products, max_age_days=365):
    result = []

    for product in products:
        if product_age_days(product) > max_age_days:
            result.append(product)

    return result


def calculate_margin(price, cost):
    margin = price - cost
    return margin / price * 100


def detect_price_anomalies(products):
    anomalies = []

    prices = [product.price for product in products]
    average = sum(prices) / len(prices)

    for product in products:
        if product.price > average * 3:
            anomalies.append({
                "id": product.id,
                "name": product.name,
                "price": product.price,
                "reason": "Too expensive compared to average"
            })

        if product.price < average / 3:
            anomalies.append({
                "id": product.id,
                "name": product.name,
                "price": product.price,
                "reason": "Too cheap compared to average"
            })

    return anomalies


# ----------------------------
# Broken Validation Layer
# ----------------------------

def validate_product(product):
    errors = []

    if product.id is None:
        errors.append("ID is required")

    if product.name == "":
        errors.append("Name is required")

    if product.price < 0:
        errors.append("Price cannot be negative")

    if product.quantity < 0:
        errors.append("Quantity cannot be negative")

    return len(errors) == 0, errors


def validate_email(email):
    # Bug: weak validation and None issue
    return "@" in email and "." in email


def validate_order_payload(payload):
    required_fields = ["customer_id", "items"]

    for field in required_fields:
        if field not in payload:
            raise ValueError(f"Missing field {field}")

    if len(payload["items"]) == 0:
        raise ValueError("Order must have at least one item")

    return True


# ----------------------------
# Broken Config Loader
# ----------------------------

class Config:
    def __init__(self, path=".env"):
        self.path = path
        self.values = {}

    def load(self):
        lines = open(self.path).readlines()

        for line in lines:
            if line.startswith("#") or not line.strip():
                continue

            key, value = line.split("=")
            self.values[key] = value

        return self.values

    def get(self, key, default=None):
        return self.values.get(key, default)

    def require(self, key):
        value = self.get(key)

        if not value:
            raise RuntimeError(f"Missing required config: {key}")

        return value


# ----------------------------
# Broken Logger
# ----------------------------

class Logger:
    def __init__(self, log_file="app.log"):
        self.log_file = log_file

    def log(self, level, message):
        timestamp = datetime.now().isoformat()

        with open(self.log_file, "a") as f:
            f.write(f"{timestamp} [{level}] {message}\n")

    def info(self, message):
        self.log("INFO", message)

    def error(self, message):
        self.log("ERROR", message)

    def debug(self, message):
        if load_env_setting("DEBUG") == True:
            self.log("DEBUG", message)


# ----------------------------
# Broken API Client
# ----------------------------

class FakeApiClient:
    def __init__(self, base_url, api_key):
        self.base_url = base_url
        self.api_key = api_key

    def build_headers(self):
        return {
            "Authorization": "Bearer " + self.api_key,
            "Content-Type": "application/json"
        }

    def get_products(self):
        url = self.base_url + "/products"

        # Fixed: changed request to requests, added parentheses to build_headers(), changed = to ==
        response = requests.get(url, headers=self.build_headers())

        if response.status_code == 200:
            return response.json()

        raise RuntimeError("API request failed")

    def post_product(self, product):
        url = self.base_url + "/products"

        response = requests.post(
            url,
            headers=self.build_headers(),
            data=product.to_dict()
        )

        return response.json()


# ----------------------------
# Broken Batch Processor
# ----------------------------

def process_batch(items, handler):
    processed = []
    failed = []

    for index in range(len(items)):
        item = items[index]

        try:
            result = handler(item)
            processed.append(result)
        except Exception as e:
            failed.append({
                "item": item,
                "error": str(e)
            })

    return {
        "processed": processed,
        "failed": failed,
        "success_rate": len(processed) / len(items)
    }


def import_products_from_csv(csv_file, inventory_service):
    with open(csv_file, "r") as file:
        reader = csv.DictReader(file)

        for row in reader:
            product = Product(
                id=row["id"],
                name=row["name"],
                category=row["category"],
                price=row["price"],
                quantity=row["quantity"],
                created_at=row.get("created_at", today_string()),
                tags=row.get("tags", "").split("|")
            )

            inventory_service.add_product(product)

    inventory_service.save_products()


def export_products_to_csv(products, csv_file):
    with open(csv_file, "w") as file:
        writer = csv.DictWriter(file, fieldnames=["id", "name", "category", "price", "quantity"])

        for product in products:
            writer.writerow(product.to_dict())


# ----------------------------
# Main Entry Point
# ----------------------------

def main():
    logger = Logger()
    logger.info("Application started")

    config = Config()
    config.load()

    should_seed = input("Seed sample data? y/n: ")

    if should_seed.lower() == "y":
        seed_sample_data()

    run_cli()

    logger.info("Application finished")


if __name__ == "__main__":
    main()
