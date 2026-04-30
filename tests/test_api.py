"""
API smoke checks for local integration.

Run this script against a running backend service.
"""
import json
import os
import requests
from dotenv import load_dotenv

API_BASE_URL = "http://127.0.0.1:8000"

load_dotenv()


def _print_header(title: str):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def test_health() -> bool:
    _print_header("TEST: health")
    try:
        response = requests.get(f"{API_BASE_URL}/health/", timeout=10)
        print("status:", response.status_code)
        print("body:", json.dumps(response.json(), ensure_ascii=False))
        return response.status_code == 200
    except Exception as exc:
        print("error:", exc)
        return False


def test_settings_roundtrip() -> bool:
    _print_header("TEST: settings read/write")
    try:
        read_response = requests.get(f"{API_BASE_URL}/settings/", timeout=10)
        print("GET /settings status:", read_response.status_code)
        if read_response.status_code != 200:
            return False
        current = read_response.json().get("settings", {})
        payload = {
            "api_base_url": current.get("api_base_url", API_BASE_URL),
            "default_score_threshold": current.get("default_score_threshold", 0.5),
            "show_references": current.get("show_references", True),
            "show_debug": not current.get("show_debug", False),
        }
        write_response = requests.put(f"{API_BASE_URL}/settings/", json=payload, timeout=10)
        print("PUT /settings status:", write_response.status_code)
        if write_response.status_code != 200:
            return False
        verify = requests.get(f"{API_BASE_URL}/settings/", timeout=10)
        latest = verify.json().get("settings", {})
        print("latest settings:", json.dumps(latest, ensure_ascii=False))
        return latest.get("show_debug") == payload["show_debug"]
    except Exception as exc:
        print("error:", exc)
        return False


def test_sessions_list() -> bool:
    _print_header("TEST: session list")
    try:
        response = requests.get(f"{API_BASE_URL}/chat/sessions", timeout=10)
        print("status:", response.status_code)
        if response.status_code != 200:
            return False
        body = response.json()
        print("count:", len(body) if isinstance(body, list) else "N/A")
        return isinstance(body, list)
    except Exception as exc:
        print("error:", exc)
        return False


def test_documents_list() -> bool:
    _print_header("TEST: document list")
    try:
        response = requests.get(f"{API_BASE_URL}/documents/", timeout=10)
        print("status:", response.status_code)
        if response.status_code != 200:
            return False
        body = response.json()
        print("body keys:", list(body.keys()))
        return "documents" in body
    except Exception as exc:
        print("error:", exc)
        return False


def test_optional_document_upload() -> bool:
    _print_header("TEST: optional upload-file")
    if not os.getenv("DASHSCOPE_API_KEY"):
        print("SKIP: DASHSCOPE_API_KEY is not set")
        return True
    try:
        files = {"file": ("smoke.txt", "smoke check document", "text/plain")}
        response = requests.post(f"{API_BASE_URL}/documents/upload-file", files=files, timeout=30)
        print("status:", response.status_code)
        print("body:", response.text[:200])
        return response.status_code == 200
    except Exception as exc:
        print("error:", exc)
        return False


def test_optional_chat() -> bool:
    _print_header("TEST: optional chat")
    if not os.getenv("OPENAI_API_KEY"):
        print("SKIP: OPENAI_API_KEY is not set")
        return True
    try:
        payload = {"message": "你好", "session_id": "smoke_test", "score_threshold": 0.5}
        response = requests.post(f"{API_BASE_URL}/chat/chat", json=payload, timeout=60)
        print("status:", response.status_code)
        print("body:", response.text[:200])
        return response.status_code == 200
    except Exception as exc:
        print("error:", exc)
        return False


def main():
    results = [
        ("health", test_health()),
        ("settings", test_settings_roundtrip()),
        ("sessions", test_sessions_list()),
        ("documents", test_documents_list()),
        ("upload-file (optional)", test_optional_document_upload()),
        ("chat (optional)", test_optional_chat()),
    ]

    _print_header("SUMMARY")
    passed = 0
    for name, ok in results:
        status = "PASS" if ok else "FAIL"
        print(f"{name:24} {status}")
        passed += int(ok)
    print("-" * 60)
    print(f"total: {passed}/{len(results)}")


if __name__ == "__main__":
    main()
