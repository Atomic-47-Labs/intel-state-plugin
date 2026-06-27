#!/usr/bin/env bash
set -euo pipefail

# intel-state installer
# Installs the 7 skills to ~/.claude/skills/ and (optionally) scaffolds a facility.
#
# Preferred path is the Claude Code marketplace:
#   /plugin marketplace add Atomic-47-Labs/intel-state-plugin
#   /plugin install intel-state@intel-state-plugin
# This script is the manual / offline alternative.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_DIR="$SCRIPT_DIR/plugin"
SKILLS_DIR="$HOME/.claude/skills"

echo "=== intel-state installer ==="
echo ""

# 1. Install skills
echo "Installing skills to $SKILLS_DIR ..."
for skill in intel-state intel-scaffolder intel-harvester intel-orchestrator intel-ingest intel-runner intel-reporter; do
  mkdir -p "$SKILLS_DIR/$skill"
  cp "$PLUGIN_DIR/skills/$skill/SKILL.md" "$SKILLS_DIR/$skill/SKILL.md"
  echo "  + $skill"
done
echo ""

# 2. Manifest template (used by /intel-scaffolder)
cp "$PLUGIN_DIR/templates/manifest-template.yaml" "$SKILLS_DIR/intel-state/manifest-template.yaml"
echo "Manifest template: $SKILLS_DIR/intel-state/manifest-template.yaml"
echo ""

# 3. Show CLAUDE.md block
echo "=== Add this to your ~/.claude/CLAUDE.md ==="
echo ""
cat "$PLUGIN_DIR/templates/claude-md-block.md"
echo ""
echo "=== End CLAUDE.md block ==="
echo ""

# 4. Optionally scaffold a facility:  ./install.sh --scaffold [target-dir]
if [[ "${1:-}" == "--scaffold" ]]; then
  TARGET="${2:-.}"
  echo "Scaffolding intel-state/ in $TARGET ..."
  cp -R "$PLUGIN_DIR/scaffold/intel-state" "$TARGET/intel-state"
  cp "$PLUGIN_DIR/templates/manifest-template.yaml" "$TARGET/intel-state/manifest.yaml"
  # per-facility dashboard generator
  mkdir -p "$TARGET/intel-state/dashboard"
  cp "$PLUGIN_DIR/reporting/template.html"         "$TARGET/intel-state/dashboard/template.html"
  cp "$PLUGIN_DIR/reporting/generate.js"           "$TARGET/intel-state/dashboard/generate.js"
  cp "$PLUGIN_DIR/reporting/config-template.yaml"  "$TARGET/intel-state/dashboard/config.yaml"
  echo "  Created $TARGET/intel-state/ (+ dashboard generator)"
  echo "  Edit $TARGET/intel-state/manifest.yaml to configure your facility."
fi

echo ""
echo "Done."
echo "  Set up a domain:   /intel-scaffolder"
echo "  Facility dashboard: node intel-state/dashboard/generate.js"
echo "  Portfolio GTM map:  python3 $PLUGIN_DIR/reporting/bundle_reports.py"
