<!-- 提案：marketing-measurement · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：consent_mode_wait, consent_denied_default -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### consent_mode_wait · online_marketing
- **主张**：同意模式（Consent Mode）应在标签触发前设置默认值；若 CMP 异步加载，可用 wait_for_update 指定等待毫秒数。
- **适用条件**：GA4/Ads 采集与隐私合规实现
- **反例条件**：若站点无 CMP 且不在需要事前同意的法域运营，可简化，但仍需保留拒绝路径
- **对 ANARI 的动作**：把 consent 实现固化为：默认全部 denied → wait_for_update → CMP 回调更新；并在 E2E 里验证事件不早发
- **出处**：Google Tag Platform · https://developers.google.com/tag-platform/security/guides/consent（tier A）

### consent_denied_default · online_marketing
- **主张**：同意模式应先设默认全部 denied（含 ad_user_data / ad_personalization），再由 CMP 按用户选择更新。
- **适用条件**：GA4 + Ads 采集实现
- **反例条件**：若在不需要事前同意的法域且无个性化广告，可简化，但需保留拒绝能力
- **对 ANARI 的动作**：我们的 consent 实现核对四个参数是否都默认 denied；E2E 验证事件不早于同意
- **出处**：Google Tag Platform · https://developers.google.com/tag-platform/security/guides/consent（tier A）
