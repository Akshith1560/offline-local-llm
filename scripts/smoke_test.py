"""Live smoke test against a running local workstation; does not download anything."""
import argparse
import json
import os
import sys
import uuid

import httpx

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", choices=["ollama","vllm"], default="ollama")
    parser.add_argument("--model")
    parser.add_argument("--documents", action="store_true")
    args = parser.parse_args()
    headers = {"X-API-Key":os.environ.get("API_KEY","")}
    with httpx.Client(base_url="http://127.0.0.1:8000", headers=headers, timeout=240, trust_env=False) as client:
        def get(path):
            r = client.get(path); r.raise_for_status(); return r.json()
        health = get("/health")
        print("Health:", health)
        available = get("/api/models")["engines"].get(args.engine,[])
        if not available:
            raise RuntimeError("No installed models available for selected engine")
        model = args.model or available[0]
        if model not in available:
            raise RuntimeError("Model not installed")
        payload = {"engine":args.engine,"model":model,"message":"Explain in one short sentence why the sky appears blue.","max_tokens":80}
        with client.stream("POST","/api/chat/stream",json=payload) as response:
            response.raise_for_status()
            output = []
            done = None
            for line in response.iter_lines():
                event = json.loads(line)
                if event["type"]=="token":
                    output.append(event["text"])
                elif event["type"]=="error":
                    raise RuntimeError(event["detail"])
                elif event["type"]=="done":
                    done=event
            if not output or done is None:
                raise RuntimeError("No complete response")
            print("Real engine response:", "".join(output))
            print("Measured stream metrics:", done.get("metrics"))
        if args.documents:
            code = "ORCHID-" + uuid.uuid4().hex[:8].upper()
            r = client.post("/api/documents/upload",files={"file":("smoke-fixture.txt",f"The unique smoke test verification code is {code}.","text/plain")})
            r.raise_for_status(); doc_id=r.json()["document_id"]
            try:
                r=client.post("/api/chat",json={**payload,"message":"What is the unique smoke test verification code? Reply with the exact code.","use_documents":True,"num_documents":5})
                r.raise_for_status(); data=r.json()
                assert any(s["doc_id"]==doc_id for s in data["sources"]), "Fixture not retrieved"
                assert code in data["response"], "Model did not reproduce reference code"
                print("PASS: live document indexing, retrieval and grounded response")
            finally:
                r=client.delete("/api/documents/"+doc_id); r.raise_for_status()
                assert all(d["id"]!=doc_id for d in get("/api/documents")["documents"])
        print("PASS: requested live smoke checks. This is not a network-isolation or GPU attestation.")

if __name__ == "__main__":
    main()
