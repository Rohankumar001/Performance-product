import time
import frappe


def before_job(job=None):
    """Trace RQ background job start."""
    pass


def after_job(job=None):
    """Trace RQ background job completion."""
    pass

