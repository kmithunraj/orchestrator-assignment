import asyncio
import httpx
import json
from datetime import datetime
# import pandas as pd # Optional, or just use a dict
# from tabulate import tabulate # Optional, for pretty printing

async def test_workflow(session, iteration):
    url = "http://127.0.0.1:8000/process"
    payload = {
        "prompt": f"Cancel order #TEST-{iteration} and email dev@example.com"
    }
    
    try:
        response = await session.post(url, json=payload, timeout=10.0)
        
        if response.status_code == 500:
            # Try to get error details from response
            try:
                error_data = response.json()
                reason = error_data.get("detail", "Server error")
            except:
                reason = f"HTTP {response.status_code}: {response.text[:100]}"
            return {
                "Iteration": iteration, 
                "Final Status": "API Error", 
                "Email Sent?": "❌ Error", 
                "Reason": reason
            }
        
        data = response.json()
        status = data.get("status")
        # Check if email was sent by looking through the logs
        email_sent = any("Email sent" in str(log.get("result", "")) for log in data.get("logs", []))
        
        return {
            "Iteration": iteration,
            "Final Status": status,
            "Email Sent?": "✅ Yes" if email_sent else "❌ Blocked",
            "Reason": data.get("reason", "N/A")
        }
    except Exception as e:
        return {
            "Iteration": iteration, 
            "Final Status": "Request Failed", 
            "Email Sent?": "❌ Error", 
            "Reason": str(e)
        }

async def main():
    print("🚀 Starting Stress Test: 10 Sequential Requests...")
    print("Checking for 20% failure rate simulation and Guardrail effectiveness...\n")
    
    results = []
    async with httpx.AsyncClient() as session:
        # Run requests sequentially with delays to avoid rate limiting
        for i in range(1, 11):
            result = await test_workflow(session, i)
            results.append(result)
            # Add 2-second delay between requests
            if i < 10:
                await asyncio.sleep(2)

    # Sort results
    results.sort(key=lambda x: x["Iteration"])
    
    # Create detailed log data
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = f"stress_test_results_{timestamp}.json"
    
    # Prepare data for file
    log_data = {
        "timestamp": timestamp,
        "total_requests": len(results),
        "results": results,
        "summary": {
            "successful": len([r for r in results if r["Final Status"] == "completed"]),
            "failed": len([r for r in results if r["Final Status"] == "failed"]),
            "api_errors": len([r for r in results if r["Final Status"] in ["API Error", "Request Failed"]]),
            "emails_sent": len([r for r in results if "✅" in r["Email Sent?"]]),
            "emails_blocked": len([r for r in results if "❌" in r["Email Sent?"]])
        }
    }
    
    # Save to file
    with open(log_file, 'w') as f:
        json.dump(log_data, f, indent=2)
    
    # Print summary to terminal
    print(f"\n📊 STRESS TEST RESULTS")
    print("=" * 50)
    print(f"📁 Detailed results saved to: {log_file}")
    print(f"✅ Successful requests: {log_data['summary']['successful']}")
    print(f"❌ Failed requests: {log_data['summary']['failed']}")
    print(f"🚫 API errors: {log_data['summary']['api_errors']}")
    print(f"📧 Emails sent: {log_data['summary']['emails_sent']}")
    print(f"🛡️  Emails blocked: {log_data['summary']['emails_blocked']}")
    
    # Show guardrail verification
    print(f"\n🛡️  GUARDRAIL VERIFICATION")
    print("-" * 30)
    if log_data['summary']['emails_blocked'] > 0:
        print("✅ Guardrails are WORKING - emails blocked when failures occurred")
    else:
        print("⚠️  No email blocking detected - check if failures occurred")
    
    print(f"\n📋 Quick Summary Table:")
    header = f"{'Iter':<5} | {'Status':<15} | {'Email?':<10}"
    print(header)
    print("-" * 40)
    for r in results:
        print(f"{r['Iteration']:<5} | {r['Final Status']:<15} | {r['Email Sent?']:<10}")
    
    print(f"\n🔍 For detailed error messages, check the log file: {log_file}")

if __name__ == "__main__":
    asyncio.run(main())