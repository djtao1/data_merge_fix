import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

BATCH_SIZE = 50


class DataMergeGroup(models.Model):
    _inherit = 'data_merge.group'

    def _cron_cleanup(self):
        groups = self.with_context(active_test=False).search([])
        total = len(groups)
        for offset in range(0, total, BATCH_SIZE):
            batch = groups[offset:offset + BATCH_SIZE]
            try:
                with self.env.cr.savepoint():
                    batch._cleanup()
                    self.env.cr.commit()
                    _logger.info(
                        "Data Merge cleanup batch %d-%d/%d done",
                        offset, min(offset + BATCH_SIZE, total), total)
            except Exception as e:
                _logger.warning(
                    "Data Merge cleanup batch %d-%d/%d skipped: %s",
                    offset, min(offset + BATCH_SIZE, total), total, e)
