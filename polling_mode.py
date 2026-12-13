"""Compatibility entry point for Square booking sync polling mode."""
from integrations.square_booking_sync.polling import PollingBookingsMonitor as PollingBookingsMonitor, main


if __name__ == "__main__":
    main()
