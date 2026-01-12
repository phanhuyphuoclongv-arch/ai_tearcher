"""
RAG Evaluation Runner
Evaluates chat API with different RAG configurations and outputs comparison metrics.

Usage:
    python backed/evaluation/run_eval.py --config pure_llm
    python backed/evaluation/run_eval.py --config basic_rag
    python backed/evaluation/run_eval.py --config enhanced_rag
    python backed/evaluation/run_eval.py --config all  # Run all three experiments
"""

import os
import sys
import json
import time
import argparse
import statistics
from typing import List, Dict, Any, Optional
from pathlib import Path
import httpx
import csv
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Configuration for different experiments
EXPERIMENT_CONFIGS = {
    "pure_llm": {
        "name": "Pure LLM (No RAG)",
        "rag_enabled": False,
        "use_rerank": False,
        "description": "Direct LLM responses without knowledge base retrieval"
    },
    "basic_rag": {
        "name": "Basic RAG",
        "rag_enabled": True,
        "use_rerank": False,
        "description": "RAG with vector search only, no reranking"
    },
    "enhanced_rag": {
        "name": "Enhanced RAG (with Rerank)",
        "rag_enabled": True,
        "use_rerank": True,
        "description": "RAG with vector search + BM25 reranking"
    }
}

class RAGEvaluator:
    """Evaluates RAG system performance across different configurations"""

    def __init__(self, base_url: str = "http://localhost:8000", api_token: Optional[str] = None):
        self.base_url = base_url
        self.api_token = api_token
        self.client = httpx.Client(timeout=30.0)

    def login(self, email: str = "test@example.com", password: str = "test123") -> str:
        """Login and get JWT token"""
        try:
            response = self.client.post(
                f"{self.base_url}/api/v1/auth/login",
                json={"email": email, "password": password}
            )
            if response.status_code == 200:
                data = response.json()
                return data["access_token"]
            else:
                print(f"Login failed: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            print(f"Login error: {e}")
            return None

    def query_chat(self, question: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Query chat API with specific configuration"""
        start_time = time.time()

        try:
            # Build request payload
            payload = {
                "question": question,
                "rag_enabled": config["rag_enabled"]
            }

            if config["rag_enabled"]:
                payload["use_rerank"] = config["use_rerank"]

            headers = {
                "Content-Type": "application/json"
            }

            if self.api_token:
                headers["Authorization"] = f"Bearer {self.api_token}"

            response = self.client.post(
                f"{self.base_url}/api/v1/chat/",
                json=payload,
                headers=headers
            )

            latency_ms = int((time.time() - start_time) * 1000)

            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "answer": data.get("answer", ""),
                    "citations": data.get("citations", []),
                    "rag_used": data.get("rag_used", False),
                    "latency_ms": latency_ms,
                    "error": None
                }
            else:
                return {
                    "success": False,
                    "answer": "",
                    "citations": [],
                    "rag_used": False,
                    "latency_ms": latency_ms,
                    "error": f"HTTP {response.status_code}: {response.text[:200]}"
                }

        except Exception as e:
            latency_ms = int((time.time() - start_time) * 1000)
            return {
                "success": False,
                "answer": "",
                "citations": [],
                "rag_used": False,
                "latency_ms": latency_ms,
                "error": str(e)
            }

    def calculate_hit_score(self, citations: List[Dict], expected_sources: List[str]) -> float:
        """
        Calculate hit score based on expected sources.
        Returns 1.0 if any expected source is found in citations, 0.0 otherwise.
        If no expected sources specified, uses weak hit criteria (non-empty citations with score > 0.3)
        """
        if not expected_sources:
            # Weak hit criteria: has citations with decent score
            if citations:
                max_score = max([c.get("score", 0) for c in citations])
                return 1.0 if max_score > 0.3 else 0.0
            return 0.0

        # Strong hit criteria: match expected sources
        if not citations:
            return 0.0

        citation_texts = []
        for c in citations:
            citation_texts.append(c.get("source", "").lower())
            citation_texts.append(c.get("snippet", "").lower())

        combined_text = " ".join(citation_texts)

        for expected in expected_sources:
            if expected.lower() in combined_text:
                return 1.0

        return 0.0

    def calculate_faithfulness_proxy(self, answer: str, citations: List[Dict]) -> float:
        """
        Proxy metric for faithfulness: does answer reference the citations?
        Simple heuristic: if citations exist, score 1.0, else 0.0
        (More sophisticated: check if answer contains citation snippets)
        """
        if not citations:
            return 0.0

        # Check if any citation snippet appears in answer
        answer_lower = answer.lower()
        for c in citations:
            snippet = c.get("snippet", "").lower()
            if snippet and len(snippet) > 20:  # Meaningful snippet
                # Check for partial overlap
                words = snippet.split()[:10]  # First 10 words
                if any(word in answer_lower for word in words if len(word) > 4):
                    return 1.0

        # At least has citations
        return 0.5

    def run_experiment(self, config_name: str, test_cases: List[Dict]) -> Dict[str, Any]:
        """Run evaluation for a specific configuration"""
        config = EXPERIMENT_CONFIGS[config_name]
        print(f"\n{'='*60}")
        print(f"Running: {config['name']}")
        print(f"Description: {config['description']}")
        print(f"{'='*60}\n")

        results = []
        latencies = []

        for i, test_case in enumerate(test_cases, 1):
            question = test_case["question"]
            case_id = test_case["id"]
            category = test_case["category"]
            expected_sources = test_case.get("expected_sources", [])

            print(f"[{i}/{len(test_cases)}] {case_id}: {question[:50]}...")

            # Query the API
            response = self.query_chat(question, config)

            # Calculate metrics
            has_citations = len(response["citations"]) > 0
            hit_score = self.calculate_hit_score(response["citations"], expected_sources)
            faithfulness = self.calculate_faithfulness_proxy(response["answer"], response["citations"])

            latencies.append(response["latency_ms"])

            result = {
                "case_id": case_id,
                "question": question,
                "category": category,
                "expected_sources": expected_sources,
                "success": response["success"],
                "answer": response["answer"][:200],  # Truncate for CSV
                "num_citations": len(response["citations"]),
                "has_citations": has_citations,
                "rag_used": response["rag_used"],
                "hit_score": hit_score,
                "faithfulness_proxy": faithfulness,
                "latency_ms": response["latency_ms"],
                "error": response["error"]
            }

            results.append(result)

            # Brief delay to avoid overwhelming API
            time.sleep(0.1)

        # Calculate aggregate metrics
        total_cases = len(results)
        successful_cases = sum(1 for r in results if r["success"])
        citation_rate = sum(1 for r in results if r["has_citations"]) / total_cases if total_cases > 0 else 0
        rag_used_rate = sum(1 for r in results if r["rag_used"]) / total_cases if total_cases > 0 else 0
        avg_hit_score = sum(r["hit_score"] for r in results) / total_cases if total_cases > 0 else 0
        avg_faithfulness = sum(r["faithfulness_proxy"] for r in results) / total_cases if total_cases > 0 else 0

        # Latency percentiles
        latencies_sorted = sorted(latencies)
        p50_idx = int(len(latencies_sorted) * 0.5)
        p95_idx = int(len(latencies_sorted) * 0.95)

        summary = {
            "config_name": config_name,
            "config_display_name": config["name"],
            "total_cases": total_cases,
            "successful_cases": successful_cases,
            "success_rate": successful_cases / total_cases if total_cases > 0 else 0,
            "citation_rate": citation_rate,
            "rag_used_rate": rag_used_rate,
            "avg_hit_score": avg_hit_score,
            "avg_faithfulness_proxy": avg_faithfulness,
            "avg_latency_ms": statistics.mean(latencies) if latencies else 0,
            "p50_latency_ms": latencies_sorted[p50_idx] if latencies_sorted else 0,
            "p95_latency_ms": latencies_sorted[p95_idx] if latencies_sorted else 0,
            "min_latency_ms": min(latencies) if latencies else 0,
            "max_latency_ms": max(latencies) if latencies else 0
        }

        print(f"\n{config['name']} Results:")
        print(f"  Success Rate: {summary['success_rate']:.1%}")
        print(f"  Citation Rate: {summary['citation_rate']:.1%}")
        print(f"  RAG Used Rate: {summary['rag_used_rate']:.1%}")
        print(f"  Avg Hit Score: {summary['avg_hit_score']:.3f}")
        print(f"  Avg Faithfulness: {summary['avg_faithfulness_proxy']:.3f}")
        print(f"  Avg Latency: {summary['avg_latency_ms']:.0f}ms")
        print(f"  P50 Latency: {summary['p50_latency_ms']:.0f}ms")
        print(f"  P95 Latency: {summary['p95_latency_ms']:.0f}ms")

        return {
            "summary": summary,
            "details": results
        }

    def save_results(self, all_results: Dict[str, Any], output_dir: str):
        """Save results to JSON and CSV files"""
        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save summary JSON
        summary_data = {
            "timestamp": timestamp,
            "experiments": {
                config_name: result["summary"]
                for config_name, result in all_results.items()
            }
        }

        summary_json_path = os.path.join(output_dir, "results_summary.json")
        with open(summary_json_path, "w", encoding="utf-8") as f:
            json.dump(summary_data, f, indent=2, ensure_ascii=False)
        print(f"\nSaved summary JSON: {summary_json_path}")

        # Save summary CSV
        summary_csv_path = os.path.join(output_dir, "results_summary.csv")
        with open(summary_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Config", "Total Cases", "Success Rate", "Citation Rate",
                "RAG Used Rate", "Avg Hit Score", "Avg Faithfulness",
                "Avg Latency (ms)", "P50 Latency (ms)", "P95 Latency (ms)"
            ])

            for config_name, result in all_results.items():
                s = result["summary"]
                writer.writerow([
                    s["config_display_name"],
                    s["total_cases"],
                    f"{s['success_rate']:.1%}",
                    f"{s['citation_rate']:.1%}",
                    f"{s['rag_used_rate']:.1%}",
                    f"{s['avg_hit_score']:.3f}",
                    f"{s['avg_faithfulness_proxy']:.3f}",
                    f"{s['avg_latency_ms']:.0f}",
                    f"{s['p50_latency_ms']:.0f}",
                    f"{s['p95_latency_ms']:.0f}"
                ])
        print(f"Saved summary CSV: {summary_csv_path}")

        # Save detailed results for each config
        for config_name, result in all_results.items():
            details_csv_path = os.path.join(output_dir, f"cases_detail_{config_name}.csv")
            with open(details_csv_path, "w", newline="", encoding="utf-8") as f:
                if result["details"]:
                    writer = csv.DictWriter(f, fieldnames=result["details"][0].keys())
                    writer.writeheader()
                    writer.writerows(result["details"])
            print(f"Saved details CSV: {details_csv_path}")

        # Identify top failures (no citations or hit failures)
        top_failures = []
        for config_name, result in all_results.items():
            for detail in result["details"]:
                if not detail["has_citations"] or detail["hit_score"] == 0:
                    top_failures.append({
                        "config": config_name,
                        "case_id": detail["case_id"],
                        "question": detail["question"],
                        "category": detail["category"],
                        "has_citations": detail["has_citations"],
                        "hit_score": detail["hit_score"],
                        "error": detail["error"]
                    })

        failures_json_path = os.path.join(output_dir, "top_failures.json")
        with open(failures_json_path, "w", encoding="utf-8") as f:
            json.dump(top_failures, f, indent=2, ensure_ascii=False)
        print(f"Saved failures JSON: {failures_json_path}")


def main():
    parser = argparse.ArgumentParser(description="RAG Evaluation Runner")
    parser.add_argument(
        "--config",
        choices=["pure_llm", "basic_rag", "enhanced_rag", "all"],
        default="all",
        help="Which experiment configuration to run"
    )
    parser.add_argument(
        "--base-url",
        default="http://localhost:8000",
        help="Base URL of the API server"
    )
    parser.add_argument(
        "--test-cases",
        default="evaluation/test_cases.json",
        help="Path to test cases JSON file"
    )
    parser.add_argument(
        "--output-dir",
        default="evaluation/results",
        help="Output directory for results"
    )

    args = parser.parse_args()

    # Load test cases
    test_cases_path = Path(__file__).parent / "test_cases.json"
    if not test_cases_path.exists():
        print(f"Error: Test cases file not found: {test_cases_path}")
        sys.exit(1)

    with open(test_cases_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        test_cases = data["test_cases"]

    print(f"Loaded {len(test_cases)} test cases")
    print(f"Categories: {set(tc['category'] for tc in test_cases)}")

    # Initialize evaluator
    evaluator = RAGEvaluator(base_url=args.base_url)

    # Login to get token
    print("\nLogging in...")
    token = evaluator.login()
    if not token:
        print("Failed to login. Continuing without authentication...")
    else:
        evaluator.api_token = token
        print("Login successful")

    # Determine which configs to run
    if args.config == "all":
        configs_to_run = ["pure_llm", "basic_rag", "enhanced_rag"]
    else:
        configs_to_run = [args.config]

    # Run experiments
    all_results = {}
    for config_name in configs_to_run:
        result = evaluator.run_experiment(config_name, test_cases)
        all_results[config_name] = result

    # Save results
    output_dir = Path(__file__).parent / "results"
    evaluator.save_results(all_results, str(output_dir))

    print(f"\n{'='*60}")
    print("Evaluation Complete!")
    print(f"Results saved to: {output_dir}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
