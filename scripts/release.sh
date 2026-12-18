#!/bin/bash
# Release script for esgcet
# Usage: ./scripts/release.sh [version]
# Example: ./scripts/release.sh 5.5.2

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Helper functions
info() { echo -e "${BLUE}ℹ${NC} $1"; }
success() { echo -e "${GREEN}✓${NC} $1"; }
warning() { echo -e "${YELLOW}⚠${NC} $1"; }
error() { echo -e "${RED}✗${NC} $1"; exit 1; }

# Check if version is provided
if [ -z "$1" ]; then
    CURRENT_VERSION=$(grep -m1 'version = ' pyproject.toml | cut -d'"' -f2)
    info "Current version: $CURRENT_VERSION"
    read -p "Enter version to release (e.g., 5.5.2): " VERSION
else
    VERSION=$1
fi

# Remove 'v' prefix if present
VERSION=${VERSION#v}

info "Starting release process for version $VERSION"
echo

# Step 1: Verify we're on integration branch
CURRENT_BRANCH=$(git branch --show-current)
if [ "$CURRENT_BRANCH" != "integration" ]; then
    warning "Not on integration branch (currently on $CURRENT_BRANCH)"
    read -p "Continue anyway? (y/N): " CONTINUE
    if [[ ! "$CONTINUE" =~ ^[Yy]$ ]]; then
        error "Aborted. Switch to integration branch first."
    fi
fi
success "On branch: $CURRENT_BRANCH"

# Step 2: Check for uncommitted changes
if [ -n "$(git status --porcelain)" ]; then
    error "Uncommitted changes detected. Commit or stash them first."
fi
success "Working directory clean"

# Step 3: Verify version in pyproject.toml matches
PYPROJECT_VERSION=$(grep -m1 'version = ' pyproject.toml | cut -d'"' -f2)
if [ "$PYPROJECT_VERSION" != "$VERSION" ]; then
    warning "pyproject.toml has version $PYPROJECT_VERSION, but releasing $VERSION"
    read -p "Update pyproject.toml to $VERSION? (y/N): " UPDATE
    if [[ "$UPDATE" =~ ^[Yy]$ ]]; then
        sed -i.bak "s/^version = \".*\"/version = \"$VERSION\"/" pyproject.toml
        rm pyproject.toml.bak
        git add pyproject.toml
        git commit -m "Bump version to $VERSION"
        success "Updated pyproject.toml to version $VERSION"
    else
        error "Aborted. Fix version mismatch first."
    fi
else
    success "Version matches: $VERSION"
fi

# Step 4: Run tests
info "Running test suite..."
if python -m pytest tests/ -q --tb=line; then
    success "All tests passed"
else
    error "Tests failed. Fix tests before releasing."
fi

# Step 5: Checkout main and merge integration
info "Merging integration into main..."
git checkout main
git pull origin main

if git merge integration --no-edit; then
    success "Merged integration into main"
else
    error "Merge conflict detected. Resolve manually and re-run."
fi

# Step 6: Test again on main
info "Running tests on main after merge..."
if python -m pytest tests/ -q --tb=line; then
    success "Tests passed on main"
else
    error "Tests failed on main. Fix before continuing."
fi

# Step 7: Extract release notes from whatsnew.rst
info "Extracting release notes..."
RELEASE_NOTES_FILE="RELEASE_NOTES_${VERSION}.md"

# Create release notes (simplified - just get the version section)
cat > "$RELEASE_NOTES_FILE" << EOF
# Release v${VERSION}

See [What's New](https://esg-publisher.readthedocs.io/en/latest/whatsnew.html#v${VERSION//./-}) for complete release notes.

## Installation

\`\`\`bash
pip install esgcet==${VERSION}
# or
conda install -c conda-forge esgcet=${VERSION}
\`\`\`

## Highlights

EOF

# Extract the section for this version from whatsnew.rst: the sub-bullet
# entries (bold titles) under the version heading, up to the next version.
awk -v ver="v${VERSION}" '
    $0 == ver { found = 1; next }
    found && /^v[0-9]/ { exit }
    found && /^  \* \*\*/ { print "-" substr($0, 4) }
' docs/whatsnew.rst >> "$RELEASE_NOTES_FILE"

if ! grep -q '^- ' "$RELEASE_NOTES_FILE"; then
    error "No release notes found for v${VERSION} in docs/whatsnew.rst. Add a section first."
fi

success "Release notes saved to $RELEASE_NOTES_FILE"
cat "$RELEASE_NOTES_FILE"
echo

# Step 7b: The docs build reads its version from pyproject.toml, so the version
# the docs will show must be the one being released.
DOCS_VERSION=$(git show main:pyproject.toml | grep -m1 'version = ' | cut -d'"' -f2)
if [ "$DOCS_VERSION" != "$VERSION" ]; then
    error "Docs version on main is ${DOCS_VERSION}, not ${VERSION}. Docs would show the wrong version."
fi
success "Docs version on main: ${DOCS_VERSION}"

# Step 8: Confirm before pushing
warning "Ready to release v${VERSION}. This will:"
echo "  1. Push main to origin"
echo "  2. Create and push tag v${VERSION}"
echo "  3. Trigger PyPI publishing"
echo "  4. Create GitHub Release"
echo
read -p "Proceed with release? (yes/N): " CONFIRM

if [ "$CONFIRM" != "yes" ]; then
    warning "Aborted. To continue manually:"
    echo "  git push origin main"
    echo "  git tag -a v${VERSION} -F $RELEASE_NOTES_FILE"
    echo "  git push origin v${VERSION}"
    exit 0
fi

# Step 9: Verify the release commit and tag BEFORE pushing anything.
# Tag the commit explicitly (not HEAD) so a checkout cannot move it, and refuse
# to continue if the commit's pyproject.toml does not carry the release version
# or if the tag already exists locally or on origin. Checking first means a
# refusal leaves the remote untouched.
RELEASE_COMMIT=$(git rev-parse main)
COMMIT_VERSION=$(git show "${RELEASE_COMMIT}:pyproject.toml" | grep -m1 'version = ' | cut -d'"' -f2)
if [ "$COMMIT_VERSION" != "$VERSION" ]; then
    error "Refusing to release: main (${RELEASE_COMMIT:0:8}) has pyproject.toml version ${COMMIT_VERSION}, not ${VERSION}"
fi
if git rev-parse -q --verify "refs/tags/v${VERSION}" >/dev/null; then
    error "Tag v${VERSION} already exists locally. Delete it or pick another version before releasing."
fi
if git ls-remote --exit-code --tags origin "refs/tags/v${VERSION}" >/dev/null 2>&1; then
    error "Tag v${VERSION} already exists on origin. Delete it or pick another version before releasing."
fi
success "Release commit ${RELEASE_COMMIT:0:8} is version ${COMMIT_VERSION}; tag v${VERSION} is free"

# Step 10: Push main and integration. Integration carries the version bump from
# step 3, so push it too; otherwise origin/integration keeps the old version.
info "Pushing main and integration to origin..."
git push origin main
git push origin integration
success "Pushed main and integration"

# Step 11: Create the annotated tag on the verified commit.
info "Creating tag v${VERSION} on ${RELEASE_COMMIT:0:8}..."
git tag -a "v${VERSION}" "$RELEASE_COMMIT" -F "$RELEASE_NOTES_FILE"
success "Created tag v${VERSION}"

# Step 11: Push tag (triggers GitHub Actions for PyPI and Release)
info "Pushing tag v${VERSION}..."
git push origin "v${VERSION}"
success "Pushed tag v${VERSION}"

echo
success "🎉 Release v${VERSION} initiated!"
echo
info "Next steps:"
echo "  1. Monitor GitHub Actions: https://github.com/ESGF/esg-publisher/actions"
echo "  2. Verify PyPI: https://pypi.org/project/esgcet/${VERSION}/"
echo "  3. Check GitHub Release: https://github.com/ESGF/esg-publisher/releases/tag/v${VERSION}"
echo "  4. Wait for conda-forge bot PR: https://github.com/conda-forge/esgcet-feedstock/pulls"
echo "     (regro-cf-autotick-bot will auto-create a PR within 24-48 hours)"
echo "  5. Review and merge the conda-forge bot PR"
echo "  6. Announce release to community"
echo
warning "Recommended: Bump to next dev version on integration"
echo "  On integration: Update pyproject.toml to ${VERSION%.*}.$((${VERSION##*.}+1))-dev"
echo

# Cleanup
rm -f "$RELEASE_NOTES_FILE"
