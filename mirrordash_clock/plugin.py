import logging

logger = logging.getLogger("mirrordash.modules.clock")

class ClockModule:
    def __init__(self, config):
        self.config = config
        self.name = "mirrordash_clock"
        global_cfg = config.get("globals", {})
        self.layout = config.get("layout", "classic")

        # 12/24 h and time zone: the clock's own choice, else the mirror's (blank = follow the mirror)
        self.format = config.get("format") or global_cfg.get("time_format", "24h")
        try:
            self.size = max(50, min(200, int(config.get("size", 100))))
        except (TypeError, ValueError, OverflowError):
            self.size = 100
        self.show_seconds = config.get("show_seconds", True)
        # The learn look's help: numbers on the dial, the time in words and in digits
        self.numbers = config.get("numbers", "both")
        self.show_words = config.get("show_words", True)
        self.show_digital = config.get("show_digital", True)
        
        # Localization and custom date layout
        self.lang = global_cfg.get("language", "en")
        self.date_format = config.get("date_format", "full")
        
        # Timezone: this clock's own, else the system's
        self.timezone_name = config.get("timezone") or global_cfg.get("timezone", "Europe/Stockholm")
        self.timezone_display = config.get("timezone_display", "none")
            
        logger.info("Initializing ClockModule with format: %s, show_seconds: %s, lang: %s, date_format: %s, timezone: %s", 
                    self.format, self.show_seconds, self.lang, self.date_format, self.timezone_name)

    async def render(self) -> str:
        """The clock's container: the page ticks the time itself, so the same HTML each round (never resent)."""
        return self.render_template(
            "clock.html",
            layout=self.layout,
            format=self.format,
            show_seconds=self.show_seconds,
            numbers=self.numbers,
            show_words=self.show_words,
            show_digital=self.show_digital,
            lang=self.lang,
            timezone=self.timezone_name,
            timezone_display=self.timezone_display,
            date_format=self.date_format,
            size=self.size
        )
