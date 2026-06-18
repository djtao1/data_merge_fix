# Data Merge Fix - Batch Cleanup

Odoo 14 Enterprise 数据去重定时任务卡死补丁。

## 问题原因

`data_merge.group._cron_cleanup()` → `_cleanup()` 存在两个致命缺陷：

1. **全量遍历无分批** — 遍历所有去重分组和分组内所有记录，整个过程在**一个数据库事务**内完成。当数据积累量大时，事务执行时间极长。
2. **无异常保护** — 任何一条记录处理出错（如关联模型被卸载、记录状态异常），整个事务卡死（`idle in transaction`），导致：
   - `ir_cron` 表被锁，**模块安装/升级被阻塞**
   - 错误信息：「Odoo is currently processing a scheduled action」

表现为 `Data Merge: Cleanup Records` 定时任务不断重启（约每10分钟），但永远不会完成（日志中只有 "Starting job" 无 "done"）。

官方在 2023-04-04 才给 `_cleanup` 加上了异常处理，但该修复仅合入 `master` 和 `16.0` 分支，**未 backport 到 Odoo 14.0**。

## 修复逻辑

继承 `data_merge.group`，重写 `_cron_cleanup()`：

| 改动 | 说明 |
|------|------|
| **分批处理** | 每批 50 个分组，避免单事务过大 |
| **异常保护** | 每批使用 `savepoint()` 包裹，出错仅跳过该批，不影响后续 |
| **逐批提交** | 每批处理完后主动 `commit()`，释放锁和连接资源 |

## 使用

```bash
# 安装模块
docker exec odoo14 gosu odoo python3 /opt/odoo/sources/odoo/odoo-bin \
  -c /opt/odoo/etc/odoo.conf -d <db_name> \
  --addons-path /opt/odoo/additional_addons,/opt/odoo/sources/odoo/odoo/addons \
  -i data_merge_fix --stop-after-init --no-http

# 重启 Odoo
docker restart odoo14
```

安装后自动生效，重新启用 `Data Merge: Cleanup Records` 定时任务即可。
