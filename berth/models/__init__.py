"""ORM models, grouped by domain area.

Imported together here so ``Base.metadata.create_all`` sees every table.
"""

from berth.models.apikey import APIKey
from berth.models.appointment import Appointment, AppointmentStatus
from berth.models.audit import AuditLog
from berth.models.billing import AccessorialCharge, BillingRule
from berth.models.carrier import Carrier, CarrierContact
from berth.models.claim import ClaimPhoto, DamageClaim
from berth.models.cost import CostCenter, CostEntry
from berth.models.detention import DetentionRecord
from berth.models.dispatch import DispatchPlan, LoadStop
from berth.models.dock import Dock, DockAssignmentRule
from berth.models.driver import Driver, DriverAssignment, DriverEndorsement, HosLog
from berth.models.edi import EdiDocument, EdiTransaction
from berth.models.equipment import Equipment, EquipmentMaintenance, EquipmentMovement
from berth.models.forecast import ForecastBucket, ForecastSnapshot
from berth.models.holiday import Holiday, OpeningHours
from berth.models.inventory import InventoryMove, StockLocation
from berth.models.invoice import CreditNote, Invoice, InvoiceLine, InvoiceStatus
from berth.models.location import Facility, StagingLocation, WarehouseZone
from berth.models.notification import Notification
from berth.models.pallet import Pallet, Sku
from berth.models.rate import Rate, Surcharge
from berth.models.receiving import ReceivingOrder, ReceivingOrderLine, ReceivingStatus
from berth.models.shipping import ShippingOrder, ShippingOrderLine, ShippingStatus
from berth.models.timezone import TimeZoneConfig
from berth.models.user import Role, User
from berth.models.yard import Yard, YardBay

__all__ = [
    "APIKey",
    "Appointment",
    "AppointmentStatus",
    "AccessorialCharge",
    "AuditLog",
    "BillingRule",
    "Carrier",
    "CarrierContact",
    "ClaimPhoto",
    "CostCenter",
    "CostEntry",
    "CreditNote",
    "DamageClaim",
    "DetentionRecord",
    "DispatchPlan",
    "Dock",
    "DockAssignmentRule",
    "Driver",
    "DriverAssignment",
    "DriverEndorsement",
    "EdiDocument",
    "EdiTransaction",
    "Equipment",
    "EquipmentMaintenance",
    "EquipmentMovement",
    "Facility",
    "ForecastBucket",
    "ForecastSnapshot",
    "Holiday",
    "HosLog",
    "Invoice",
    "InvoiceLine",
    "InvoiceStatus",
    "InventoryMove",
    "LoadStop",
    "Notification",
    "OpeningHours",
    "Pallet",
    "Rate",
    "ReceivingOrder",
    "ReceivingOrderLine",
    "ReceivingStatus",
    "Role",
    "ShippingOrder",
    "ShippingOrderLine",
    "ShippingStatus",
    "Sku",
    "StagingLocation",
    "StockLocation",
    "Surcharge",
    "TimeZoneConfig",
    "User",
    "WarehouseZone",
    "Yard",
    "YardBay",
]
