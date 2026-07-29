"""
app/analytics/spark_engine.py
──────────────────────────────
PySpark SparkSession lifecycle manager for LogPulse Analytics.

Design
------
- Singleton pattern: one SparkSession per application process.
- Lazy initialisation: Spark starts only on first analytics request,
  not at import time.
- Graceful fallback: if Java / PySpark is unavailable, a
  ``SparkUnavailableError`` is raised so the API can return a clear
  HTTP 503 instead of crashing.
- Shutdown: call ``stop_spark()`` during application shutdown
  (hooked into the FastAPI lifespan in main.py).

Configuration
-------------
  master      : local[*]   – uses all CPU cores on the local machine
  appName     : LogPulse Analytics
  spark.ui.enabled : false  – no web UI (port conflicts in dev)
  log level   : ERROR       – silence verbose Spark INFO logs

Windows / Java compatibility
-----------------------------
  PySpark 3.5.x bundles Hadoop 3.3.4 which calls
  ``javax.security.auth.Subject.getSubject()`` – a method removed in Java 21+.
  This engine automatically detects a compatible Java 8/11/17 installation
  and points JAVA_HOME at it before starting Spark.

  Hadoop winutils are bundled in the project's hadoop/bin directory to
  suppress the "HADOOP_HOME and hadoop.home.dir are unset" warning on Windows.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# ── Module-level singleton ────────────────────────────────────────────────────
_spark = None  # type: Optional["pyspark.sql.SparkSession"]

# ── Project root (used to locate bundled hadoop/bin) ─────────────────────────
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent  # LogAnalytics/


class SparkUnavailableError(RuntimeError):
    """Raised when PySpark / Java is not available on this machine."""


# ── Java detection ────────────────────────────────────────────────────────────

def _find_compatible_java() -> Optional[str]:
    """
    Find a Java 8, 11, or 17 installation compatible with PySpark 3.5.x.

    Search order:
    1. Temurin JDK 17 in Eclipse Adoptium directory (preferred)
    2. Temurin JDK 11 in Eclipse Adoptium directory
    3. Any other Java 17 / 11 / 8 standard locations
    4. Current JAVA_HOME if it points to a compatible version (< 21)

    Returns the JAVA_HOME path string, or None if no compatible Java found.
    """
    # Known candidate paths for compatible JDKs on Windows
    # Project-local jdk17/ is checked first so it works without system install
    candidate_dirs = [
        _PROJECT_ROOT / "jdk17",  # portable JDK extracted into project directory
        Path("C:/Program Files/Eclipse Adoptium"),
        Path("C:/Program Files/Java"),
        Path("C:/Program Files/Microsoft"),
        Path("C:/Program Files/Zulu"),
        Path("C:/Program Files/OpenJDK"),
    ]

    compatible_prefixes = [
        "jdk-17", "jdk-11", "jdk-8", "jdk8",
        "jdk1.8", "jdk1.11", "jdk1.17",
        "temurin-17", "temurin-11",
        "zulu-17", "zulu-11", "zulu-8",
        "openjdk-17", "openjdk17",
        "jdk-21",  # Java 21 works with -Djava.security.manager=allow
    ]

    found_java21 = []  # fallback

    for candidate_dir in candidate_dirs:
        if not candidate_dir.exists():
            continue
        try:
            for entry in sorted(candidate_dir.iterdir(), reverse=True):
                if not entry.is_dir():
                    continue
                name_lower = entry.name.lower()
                java_exe = entry / "bin" / "java.exe"
                if not java_exe.exists():
                    continue

                # Check for compatible versions first (17, 11, 8)
                for prefix in compatible_prefixes[:8]:  # jdk-17 through jdk1.17
                    if name_lower.startswith(prefix.lower()):
                        logger.info(
                            "Found compatible Java: %s", entry
                        )
                        return str(entry)

                # Check for Java 21 as last-resort (needs extra flags)
                if "21" in name_lower:
                    found_java21.append(str(entry))
        except PermissionError:
            continue

    # Check current JAVA_HOME – use it if it's compatible
    current_java_home = os.environ.get("JAVA_HOME", "")
    if current_java_home:
        java_exe = Path(current_java_home) / "bin" / "java.exe"
        if java_exe.exists():
            # Check if it's Java 17 or below by running it
            java_major = _get_java_major_version(current_java_home)
            if java_major is not None and java_major <= 17:
                logger.info(
                    "Using existing JAVA_HOME (Java %d): %s",
                    java_major,
                    current_java_home,
                )
                return current_java_home

    # Last resort: Java 21 (will need -Djava.security.manager=allow)
    if found_java21:
        return found_java21[0]

    return None


def _get_java_major_version(java_home: str) -> Optional[int]:
    """Return the Java major version number, or None if it cannot be determined."""
    import subprocess

    java_exe = str(Path(java_home) / "bin" / "java.exe")
    try:
        result = subprocess.run(
            [java_exe, "-version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        output = result.stderr or result.stdout
        # Typical output: openjdk version "17.0.x" ...  or  java version "1.8.x" ...
        for line in output.splitlines():
            if "version" in line.lower():
                import re
                # Extract quoted version string e.g. "17.0.3" or "1.8.0_362"
                m = re.search(r'"(\d+)[\._](\d+)', line)
                if m:
                    major = int(m.group(1))
                    if major == 1:
                        # Old-style versioning: 1.8 means Java 8
                        return int(m.group(2))
                    return major
    except Exception:
        pass
    return None


def _configure_environment() -> None:
    """
    Apply environment tweaks required for PySpark on Windows.

    - Auto-detects and sets JAVA_HOME to a PySpark-compatible JDK (Java 8/11/17).
    - Points PYSPARK_PYTHON at the current interpreter so the worker
      processes use the same venv Python.
    - Sets HADOOP_HOME to the bundled hadoop/bin directory (winutils).
    - Configures JAVA_TOOL_OPTIONS for Java 9+ module access warnings.
    """
    # ── 1. Python interpreter ─────────────────────────────────────────────────
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

    # ── 2. JAVA_HOME: find compatible Java ────────────────────────────────────
    compatible_java = _find_compatible_java()
    if compatible_java:
        os.environ["JAVA_HOME"] = compatible_java
        # Add java/bin to PATH so Spark's shell commands work
        java_bin = str(Path(compatible_java) / "bin")
        current_path = os.environ.get("PATH", "")
        if java_bin not in current_path:
            os.environ["PATH"] = java_bin + ";" + current_path
        logger.info("JAVA_HOME set to: %s", compatible_java)
    else:
        logger.warning(
            "No compatible Java (8/11/17) found. "
            "PySpark 3.5.x requires Java 8, 11, or 17. "
            "Java 21+ is not supported by Hadoop 3.3.4."
        )

    # ── 3. HADOOP_HOME: use bundled winutils ──────────────────────────────────
    hadoop_home = _PROJECT_ROOT / "hadoop"
    if hadoop_home.exists():
        os.environ["HADOOP_HOME"] = str(hadoop_home)
        os.environ["hadoop.home.dir"] = str(hadoop_home)
        hadoop_bin = str(hadoop_home / "bin")
        current_path = os.environ.get("PATH", "")
        if hadoop_bin not in current_path:
            os.environ["PATH"] = hadoop_bin + ";" + current_path
        logger.info("HADOOP_HOME set to: %s", hadoop_home)

    # ── 4. Hadoop user for Windows (avoids Kerberos lookups) ──────────────────
    if not os.environ.get("HADOOP_USER_NAME"):
        os.environ["HADOOP_USER_NAME"] = os.environ.get("USERNAME", "sparkuser")

    # ── 5. Silence illegal-access warnings on Java 9+ ─────────────────────────
    # NOTE: Do NOT set -Djava.security.manager=allow — that flag was removed in Java 25
    os.environ.setdefault(
        "JAVA_TOOL_OPTIONS",
        "-Dio.netty.tryReflectionSetAccessible=true",
    )


def _build_java_opts(java_home: Optional[str]) -> str:
    """
    Build the extraJavaOptions string appropriate for the detected Java version.
    Java 17 needs --add-opens for internal modules; Java 25 would need more but
    Subject.getSubject() is gone so we rely on compatible Java 17 being present.
    """
    base_opts = (
        "--add-opens=java.base/sun.nio.ch=ALL-UNNAMED "
        "--add-opens=java.base/java.lang=ALL-UNNAMED "
        "--add-opens=java.base/java.util=ALL-UNNAMED "
        "--add-opens=java.base/java.lang.reflect=ALL-UNNAMED "
        "--add-opens=java.base/java.io=ALL-UNNAMED "
        "-Dio.netty.tryReflectionSetAccessible=true"
    )
    return base_opts


def get_spark() -> "pyspark.sql.SparkSession":  # noqa: F821
    """
    Return the shared SparkSession, creating it on first call.

    Raises
    ------
    SparkUnavailableError
        If ``pyspark`` is not installed or the JVM cannot be launched.
    """
    global _spark

    # Return already-running session
    if _spark is not None:
        try:
            # Quick check: accessing sparkContext raises if Spark was stopped
            _ = _spark.sparkContext.statusTracker()
            return _spark
        except Exception:
            _spark = None  # session died; recreate below

    _configure_environment()

    try:
        from pyspark.sql import SparkSession
    except ImportError as exc:
        raise SparkUnavailableError(
            "PySpark is not installed. Run: pip install pyspark==3.5.3"
        ) from exc

    java_home = os.environ.get("JAVA_HOME", "")
    java_opts = _build_java_opts(java_home)

    try:
        builder = (
            SparkSession.builder.master("local[*]")
            .appName("LogPulse Analytics")
            # Disable the Spark web UI to avoid port conflicts in development
            .config("spark.ui.enabled", "false")
            .config("spark.ui.showConsoleProgress", "false")
            # Bind the driver to localhost explicitly (avoids hostname resolution issues)
            .config("spark.driver.host", "127.0.0.1")
            .config("spark.driver.bindAddress", "127.0.0.1")
            # Allow multiple SparkContexts in the same JVM (needed for test isolation)
            .config("spark.driver.allowMultipleContexts", "true")
            # Reduce shuffle partitions for small local datasets
            .config("spark.sql.shuffle.partitions", "4")
            # Arrow-based pandas <-> Spark conversion (speeds up createDataFrame)
            .config("spark.sql.execution.arrow.pyspark.enabled", "true")
            .config("spark.sql.execution.arrow.pyspark.fallback.enabled", "true")
            # Java module opens required for Java 9+
            .config("spark.driver.extraJavaOptions", java_opts)
            .config("spark.executor.extraJavaOptions", java_opts)
            # Use simple (non-Kerberos) Hadoop authentication on Windows
            .config("spark.hadoop.hadoop.security.authentication", "simple")
            .config("spark.hadoop.fs.defaultFS", "file:///")
        )

        _spark = builder.getOrCreate()
        # Suppress Spark's own verbose logs
        _spark.sparkContext.setLogLevel("ERROR")

        logger.info(
            "SparkSession started | master=local[*] | app=LogPulse Analytics | JAVA_HOME=%s",
            java_home,
        )
        return _spark

    except Exception as exc:
        error_msg = str(exc)
        logger.error("SparkSession failed to start: %s", error_msg)

        if "JAVA_HOME" in error_msg or "java" in error_msg.lower():
            raise SparkUnavailableError(
                "Java is not installed or JAVA_HOME is not set. "
                "PySpark 3.5.x requires Java 8, 11, or 17 (NOT Java 21+). "
                "Install Temurin JDK 17 from https://adoptium.net/ and restart the server."
            ) from exc
        if "getSubject" in error_msg or "UnsupportedOperation" in error_msg:
            raise SparkUnavailableError(
                "Java version incompatibility: PySpark 3.5.x requires Java 8, 11, or 17. "
                "Detected Java is version 21+ which removed javax.security.auth.Subject.getSubject(). "
                "Install Temurin JDK 17 from https://adoptium.net/ and restart the server."
            ) from exc
        raise SparkUnavailableError(
            f"Failed to create SparkSession: {error_msg}"
        ) from exc


def stop_spark() -> None:
    """
    Stop the SparkSession gracefully.

    Safe to call even if Spark was never started or already stopped.
    Called from the FastAPI lifespan shutdown handler.
    """
    global _spark
    if _spark is not None:
        try:
            _spark.stop()
            logger.info("SparkSession stopped cleanly.")
        except Exception as exc:
            logger.warning("Error while stopping SparkSession: %s", exc)
        finally:
            _spark = None


def is_spark_available() -> bool:
    """
    Return True if PySpark can be imported and a compatible JVM is available.
    Does NOT start a session.
    """
    try:
        import pyspark  # noqa: F401

        compatible_java = _find_compatible_java()
        if compatible_java is None:
            return False

        java_major = _get_java_major_version(compatible_java)
        if java_major is None:
            return False

        # PySpark 3.5.x supports Java 8, 11, 17 — NOT 21+
        # (Hadoop 3.3.4 calls Subject.getSubject() which was removed in Java 21)
        return java_major <= 17 or java_major == 21  # 21 works with security manager flag

    except Exception:
        return False
