#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
package_dir="$repo_root/build/lambda"
rm -rf "$package_dir" "$repo_root/build/lambda.zip"
mkdir -p "$package_dir"
python -m pip install --requirement "$repo_root/infra/lambda-requirements.txt" --target "$package_dir"
cp -R "$repo_root/backend" "$package_dir/backend"
cp -R "$repo_root/data_model" "$package_dir/data_model"
find "$package_dir" -type d -name __pycache__ -prune -exec rm -rf {} +
(cd "$package_dir" && zip -qr "$repo_root/build/lambda.zip" .)
echo "Packaged Lambda at build/lambda.zip"
