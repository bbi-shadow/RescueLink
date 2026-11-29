# Source from the repository: source scripts/dev_env.sh
# Prefer workspace tools when installed; keep existing system tools otherwise.
RESCUELINK_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [ -x "$RESCUELINK_ROOT/.tools/venv312/bin/python" ]; then
  export PATH="$RESCUELINK_ROOT/.tools/venv312/bin:$PATH"
fi
if [ -x "$RESCUELINK_ROOT/.tools/flutter/bin/flutter" ]; then
  export PATH="$RESCUELINK_ROOT/.tools/flutter/bin:$PATH"
fi
if [ -x "$RESCUELINK_ROOT/.tools/jdk/bin/java" ]; then
  export JAVA_HOME="$RESCUELINK_ROOT/.tools/jdk"
  export PATH="$JAVA_HOME/bin:$PATH"
fi
if [ -d "$RESCUELINK_ROOT/.tools/android-sdk" ]; then
  export ANDROID_HOME="$RESCUELINK_ROOT/.tools/android-sdk"
  export ANDROID_SDK_ROOT="$ANDROID_HOME"
  export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
fi
export GRADLE_USER_HOME="$RESCUELINK_ROOT/.tools/gradle"
export PLAYWRIGHT_BROWSERS_PATH="$RESCUELINK_ROOT/.tools/browsers"
