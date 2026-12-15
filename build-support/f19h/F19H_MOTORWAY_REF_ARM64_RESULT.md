# F19H motorway reference speed (changed translation unit)

- Previous ARM64: Run 49605810475 / Artifact 16912425469 / saved commit `e3a326a31d355f93a237f4fcb053226ec13347b1` (inherited, no old tests repeated).
- New source policy: commit `ee22cd9733f0180cda8bb80b9e5168ec8cac752d`.
- Source patch: commit `bd85e0cc03a5dfc6565fcb47046d99db47cb98c2`.
- Workflow: commit `463211f4ac8d7dbecaad24429f9fbc6c48bdc7d6`.
- ARM64 compile and artifact upload: Run 49608055632 / Job 152769399798 steps 5–6 PASS; separately corrected host replay pending at time of this manifest.
- Artifact 16912716806, 162499 bytes, SHA256 `c7314f95e27b8fffd6c9da9dcbe0b34a4c857d37500e2f5a23432ee88fcde06b` (downloaded and independently matched).
- ELF64 AArch64 `F19H_geometry_arm64.o` 868232 bytes, SHA256 `f6b83b601ea7c393bef309e5aab3ffcb0d65069d63a247dd289674fa07f6eac5`.
- Source SHA256 `226910f3b87ac735f07323b9fa9f70d629c747459a503ad6bb37dcc8678b273a`; patch SHA256 `5c2e9d2d4db4d661acc85b2b00a91a00b816dd850833b5791ee55aac32fa36bb`.
- Explicitly found `Cb6MotorwaySpeedCap`, `Cb6RoadSpeed`, `RoadGeometry::Load` symbols. 8 exact groups / 4 guards / 8 directional model checks PASS.
- Preserve byte-for-byte ARM64 object permanently: delta commit `94d887411f306351dc511cb8c08d1de18340dd7e`; `F19H_geometry_arm64.delta.zst.b64` contains base64 of 54797-byte delta, SHA256 `18c113f117ca4f24ec430653b07ca771a9fcd87e08bd962f714f605a58e965e4`. Restore against previous `F19H_geometry_arm64.o` (862200 bytes, SHA256 `481580b936e93c1695dd500de419a8ba57b33d5430bf8e18e5133cf18069d7f8`), already saved in original speed artifact archive. Restoration executed and `cmp` PASS.

```
base64 -d F19H_geometry_arm64.delta.zst.b64 > F19H_geometry_arm64.delta.zst
zstd -d --patch-from=previous/F19H_geometry_arm64.o F19H_geometry_arm64.delta.zst -o F19H_geometry_arm64.o
sha256sum F19H_geometry_arm64.o
```

This is a native speed-estimation ceiling, not a legal maximum-speed attribute. Explicit speed preserved, unmatched/mixed groups preserved, no road index, fare keys, routing algorithm or APK modified. Real route results have not been certified by this ARM64 manifest.
