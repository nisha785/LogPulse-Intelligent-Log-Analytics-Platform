"""
scripts/install_java_check.py
──────────────────────────────
Helper script: checks if Java is installed and Spark can start.
Run with:  venv\Scripts\python scripts/install_java_check.py
"""

import subprocess
import sys
import os

def check_java():
    print("=" * 60)
    print("  LogPulse Phase 3 – Java / PySpark Environment Check")
    print("=" * 60)

    # Check JAVA_HOME
    java_home = os.environ.get("JAVA_HOME", "")
    print(f"\n[1] JAVA_HOME = '{java_home}'")
    if not java_home:
        print("    NOT SET. Please install Java and set JAVA_HOME.")
    else:
        print("    Set OK.")

    # Check java binary
    print("\n[2] Checking 'java' command ...")
    try:
        result = subprocess.run(
            ["java", "-version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        version_output = result.stderr or result.stdout
        if result.returncode == 0:
            print("    Java found:", version_output.strip().split("\n")[0])
        else:
            print("    Java NOT found. Error:", version_output[:100])
    except FileNotFoundError:
        print("    Java NOT found in PATH.")
    except Exception as e:
        print(f"    Error checking java: {e}")

    # Check PySpark
    print("\n[3] Checking PySpark import ...")
    try:
        import pyspark
        print(f"    PySpark version: {pyspark.__version__} -- OK")
    except ImportError:
        print("    PySpark NOT installed. Run: pip install pyspark==3.5.3")

    # Try starting a SparkSession
    print("\n[4] Attempting SparkSession startup ...")
    try:
        from app.analytics.spark_engine import get_spark, stop_spark
        spark = get_spark()
        print(f"    SparkSession started! Spark version: {spark.version}")

        # Quick DataFrame test
        data = [("INFO", "AuthService", 10), ("ERROR", "PaymentService", 3)]
        df = spark.createDataFrame(data, ["level", "service", "count"])
        total = df.count()
        print(f"    Test DataFrame created with {total} rows -- OK")

        stop_spark()
        print("    SparkSession stopped cleanly -- OK")
        print("\n    RESULT: Spark is READY. Analytics APIs will work.")

    except Exception as e:
        print(f"    Spark could NOT start: {e}")
        print("\n    RESULT: Analytics APIs will return HTTP 503.")
        print("\n    To fix:")
        print("    1. Download Java 11 from: https://adoptium.net/")
        print("    2. Install it (choose 'Set JAVA_HOME variable' during install).")
        print("    3. Restart your terminal / VS Code.")
        print("    4. Run this script again to verify.")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    # Ensure project root is importable
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, project_root)
    check_java()
