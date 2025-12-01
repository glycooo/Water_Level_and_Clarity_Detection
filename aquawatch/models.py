from django.db import models
from django.utils import timezone
import uuid

# Create your models here.

class WaterLevel(models.Model):
    """Model to store water level readings"""
    level = models.FloatField(help_text="Water level in percentage (0-100)")
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    location = models.CharField(max_length=100, default="Main Reservoir", help_text="Location identifier")
    notes = models.TextField(blank=True, null=True, help_text="Additional notes")
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Water Level Reading"
        verbose_name_plural = "Water Level Readings"
    
    def __str__(self):
        return f"{self.location} - {self.level}% at {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"

class WaterClarity(models.Model):
    """Model to store water clarity readings"""
    clarity = models.FloatField(help_text="Water clarity in percentage (0-100)")
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    location = models.CharField(max_length=100, default="Main Reservoir", help_text="Location identifier")
    notes = models.TextField(blank=True, null=True, help_text="Additional notes")
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Water Clarity Reading"
        verbose_name_plural = "Water Clarity Readings"
    
    def __str__(self):
        return f"{self.location} - {self.clarity}% at {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"


class ESP32Device(models.Model):
    """Model to manage ESP32 devices and their API keys."""
    name = models.CharField(max_length=100, help_text="Device name/identifier")
    api_key = models.CharField(
        max_length=64,
        unique=True,
        default=uuid.uuid4,
        help_text="Unique API key for the device",
    )
    location = models.CharField(max_length=100, default="Main Reservoir", help_text="Device location")
    is_active = models.BooleanField(default=True, help_text="Whether the device is active")
    created_at = models.DateTimeField(default=timezone.now)
    last_used = models.DateTimeField(null=True, blank=True, help_text="Last time the API key was used")
    description = models.TextField(blank=True, null=True, help_text="Device description/notes")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "ESP32 Device"
        verbose_name_plural = "ESP32 Devices"

    def __str__(self):
        state = 'Active' if self.is_active else 'Inactive'
        return f"{self.name} - {self.location} ({state})"

    def generate_new_key(self):
        """Generate and persist a new API key for this device."""
        self.api_key = str(uuid.uuid4())
        self.save(update_fields=['api_key'])
        return self.api_key
