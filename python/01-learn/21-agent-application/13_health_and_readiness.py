"""Lesson 13: separate process health from dependency readiness."""

from production_support import ServiceHealth

health = ServiceHealth()
print("live:", health.liveness())
print("ready:", health.readiness())

health.dependencies_ready = False
print("dependency unavailable:", health.readiness())

health.dependencies_ready = True
health.shutting_down = True
print("live during shutdown:", health.liveness())
print("during shutdown:", health.readiness())
