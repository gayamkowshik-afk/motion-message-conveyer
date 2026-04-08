#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────
# push_to_github.sh
# Run this script to push the project to a new GitHub repository.
# Usage: bash push_to_github.sh YOUR_GITHUB_USERNAME
# ─────────────────────────────────────────────────────────────────

set -e

GITHUB_USERNAME="${1:-YOUR_USERNAME}"
REPO_NAME="motion-message-conveyer"
REPO_DESC="Motion-based message conveyer for disabled people — hand gestures, face direction, ASL finger spelling"

echo ""
echo "🤲 Motion Message Conveyer — GitHub Push Script"
echo "================================================"
echo ""

# ── Step 1: Check git ────────────────────────────────────────────
if ! command -v git &>/dev/null; then
  echo "❌ git is not installed. Install it first: https://git-scm.com"
  exit 1
fi
echo "✅ git found: $(git --version)"

# ── Step 2: Check gh CLI (optional but recommended) ──────────────
if command -v gh &>/dev/null; then
  echo "✅ GitHub CLI found. Will use it to create the repo automatically."
  USE_GH=true
else
  echo "ℹ️  GitHub CLI not found. You'll create the repo manually on github.com"
  USE_GH=false
fi

# ── Step 3: Init local git repo ──────────────────────────────────
echo ""
echo "📦 Initialising git repository..."
git init
git checkout -b main
git add .
git commit -m "🎉 Initial commit: Motion-Based Message Conveyer

Complete assistive communication system featuring:
- Hand gesture detection (10+ gestures) via MediaPipe
- Face direction & head pose tracking (nod, shake, look L/R/U/D)
- ASL finger spelling A-Z with word/sentence composition
- FastAPI backend with WebSocket real-time streaming
- React 18 dashboard with live camera feed overlay
- Text-to-speech output for all detected messages
- Custom gesture training pipeline
- MJPEG video stream with landmark annotations
- Docker support
- GitHub Actions CI pipeline"

echo "✅ Git repository initialised with initial commit."

# ── Step 4: Create GitHub repo ───────────────────────────────────
echo ""
if [ "$USE_GH" = true ]; then
  echo "🚀 Creating GitHub repository via gh CLI..."
  gh repo create "$REPO_NAME" \
    --public \
    --description "$REPO_DESC" \
    --source=. \
    --remote=origin \
    --push
  echo ""
  echo "✅ Repository created and pushed!"
  echo "🔗 https://github.com/$GITHUB_USERNAME/$REPO_NAME"
else
  echo "📋 Manual steps:"
  echo ""
  echo "  1. Go to: https://github.com/new"
  echo "  2. Repository name: $REPO_NAME"
  echo "  3. Description: $REPO_DESC"
  echo "  4. Visibility: Public"
  echo "  5. Do NOT add README/gitignore (we already have them)"
  echo "  6. Click 'Create repository'"
  echo ""
  echo "  Then run:"
  echo ""
  echo "    git remote add origin https://github.com/$GITHUB_USERNAME/$REPO_NAME.git"
  echo "    git push -u origin main"
  echo ""
fi

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "🎉 Done! Your project is on GitHub."
echo ""
echo "Next steps:"
echo "  • Add a star ⭐ to your own repo"
echo "  • Add topics: assistive-technology, mediapipe, sign-language, python"
echo "  • Enable GitHub Pages for docs/ (optional)"
echo "═══════════════════════════════════════════════════════════"
