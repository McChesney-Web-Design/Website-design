# Verified binary asset transfer

Use whenever an authorized project requires exact uploaded photos, logos or other binary files in GitHub, including targeted asset-only requests. Prefer direct authorized Git/byte upload when available; use the connector's Base64 blob API when the runtime and GitHub connection cannot exchange binary files directly. Do not ask the owner to upload manually until supported routes have been attempted or ruled out. Use private client repos, $0 additional spend, no account permission expansion, no public release or automatic merge. Never store client images or their encoded contents in the public agency toolkit.

## 1. Establish the transfer contract

- Read supplied instructions, safely inspect archives (reject traversal, ambiguous names, symlinks and unreasonable extraction sizes); select exact authorized originals. Check asset rights, destination repository visibility, branch, PR, expected paths, replacement permission, commit scope and message. Inspect the current ref and prior changed-file list. Do not assume a new branch is allowed.
- Preserve original bytes, names and extensions unless explicitly asked to change them. Open/decode images locally; record actual format and dimensions. Compute byte count, MD5 (for supplied comparison), SHA-256 and Git blob SHA-1 (hash of ASCII "blob ", decimal byte count, NUL and original bytes). Compare any supplied expectations; stop on mismatch. Do not use a re-rendered image, thumbnail, screenshot, generated replacement, image asset pointer or resized preview as the raw source.

## 2. Lossless bridge when direct Git upload is unavailable

- Run from the toolkit: `python3 scripts/binary_asset_transfer.py prepare SOURCE TEMP_ENCODED.txt TEMP_MANIFEST.json`. Use new temporary paths outside all repositories. The helper creates canonical Base64 wrapped at 128 characters per line and a fingerprint manifest; it makes no network calls. `python3 scripts/binary_asset_transfer.py verify TEMP_ENCODED.txt TEMP_MANIFEST.json` checks exact roundtrip.
- If the GitHub connector cannot read local paths, use a supported private file-transfer surface accessible to both authorized tools. In ChatGPT, where permitted and available, upload the temporary Base64 **text** file to the owner's private Library (not a public URL or external file host); rediscover its actual file ID with Library listing/search and read that exact snapshot in pages. Do not send client data to another service or add a new account. If the owner or project forbids temporary storage, stop or use a permitted direct path.
- Assemble the returned text programmatically in the connector execution environment, not in model-generated prose. Read sequential pages, check their starting lines, advance using returned pagination, reject incomplete/ambiguous data and unexpected warnings, remove only whitespace, and confirm canonical Base64 character set and expected length (4 * ceil(byte_count / 3)). Do not print the encoded asset to chat or logs. Do not assume image pointers or text truncation contain the original bytes.
- Call GitHub create_blob with the exact Base64 content and encoding="base64". Compare returned SHA with the locally computed Git blob SHA before touching any branch. If any blob fails, leave the branch unchanged. For oversized files, unsupported connectors, Git LFS pointers or inaccessible file surfaces, use an authorized direct Git path or explicitly report the blocker; never substitute or truncate.

## 3. One atomic commit, exact scope

- Re-read the authorized branch head and base tree. Check target paths for existing files and honor replacement rules. Create a tree based on that existing tree with only the intended path/mode/type/blob SHA entries. Create one commit using the captured parent and requested message. Read the commit diff before advancing the branch: verify exact file set, statuses, blob SHAs and parent. Reject unexpected changes.
- Advance only the authorized ref with a non-force fast-forward and expected-head guard when supported; do not bypass branch protection or force-push. If the head changed, inspect and replan rather than overwrite. If a PR is requested, preserve its draft/approval state; do not merge or deploy without separate approval. Existing authorized automation may run; check release restrictions before pushing.

## 4. Read back and prove

- Fetch each exact path from the branch with Base64 encoding, decode, and independently verify byte count, checksums, blob SHA and format/dimensions against the local manifest. If the runtime can receive the readback bytes, open/decode the image; otherwise use a byte-identical hash plus format-header check and label visual rendering untested. Never claim a real browser render from a hash check.
- Check the new commit and PR changed-file list: both expected asset additions, no other changes in this commit; prior PR changes may remain. Record commit SHA, file URLs, verification results and outstanding browser/mobile/reduced-motion checks. Delete or trash only temporary bridge files created for this task and report any cleanup failure.
- Asset transfer is not release approval. Run actual page-rendering QA separately if in scope and authorized. No new public access, deployments or merge implied.

## Regression and learning

The verified approach is based on an actual two-JPEG transfer through Base64 blobs, one commit, branch readback and matching MD5/dimensions. The public toolkit deliberately omits client identifiers, photos and source URLs. The helper is provider-independent; it does not perform GitHub actions or grant access. Run `python3 -m unittest discover -s tests/operations -p 'test_binary_asset_transfer.py' -v` for exact roundtrip, Git object hashing, truncation/corruption and paged text reconstruction. Revalidate the actual transfer for every project. Record meaningful exceptions privately through the existing agency-continuous-improvement workflow.
