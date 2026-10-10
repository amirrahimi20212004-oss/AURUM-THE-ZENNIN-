//+------------------------------------------------------------------+
//| AurumP912QuoteRecorder.mq5                                       |
//| Aurum P912 - READ-ONLY bid/ask quote recorder.                   |
//|                                                                  |
//| Records timestamped bid/ask/spread observations for exactly two  |
//| symbols (US500.cash, US100.cash) to a CSV under                  |
//|   <MT5 data folder>/MQL5/Files/Aurum/P912/                       |
//| plus a separate audit log in the same folder.                    |
//|                                                                  |
//| This program contains no trade, order, position, network, DLL or |
//| account-modification calls. It only reads quotes via             |
//| SymbolInfoTick and writes local files inside the MT5 sandbox.    |
//| It works with Algo Trading switched OFF and must be attached     |
//| with "Allow Algo Trading" left unchecked.                        |
//+------------------------------------------------------------------+
#property copyright   "Aurum"
#property version     "1.00"
#property description "Aurum P912 read-only quote recorder (US500.cash, US100.cash)."
#property description "Never trades. Writes CSV + audit log to MQL5/Files/Aurum/P912/."

//--- inputs (the symbol list is deliberately NOT an input)
input int InpTimerMs          = 250;  // Poll interval in ms (50..5000)
input int InpStaleSeconds     = 30;   // Quote age (s) above which a quote is stale and not recorded
input int InpHeartbeatSeconds = 60;   // Audit heartbeat interval in seconds
input int InpFlushMs          = 1000; // Max ms between CSV flushes to disk
input string InpRequiredServerPrefix = "FTMO-Demo"; // Record only when the trade server name starts with this

#define P912_RECORDER_VERSION "1.0.0"
#define P912_DIR              "Aurum\\P912\\"
#define P912_LOCK_GV          "AURUM_P912_RECORDER_LOCK"
#define P912_HB_GV            "AURUM_P912_RECORDER_HEARTBEAT"
#define P912_LOCK_STALE_S     120
#define P912_TS_RESOLUTION_MS 1000
#define P912_NUM_SYMBOLS      2

#define P912_CSV_HEADER "timestamp_utc,timestamp_local,symbol,bid,ask,spread_points,digits,point_size,quote_time_utc,quote_age_ms,connection_status,session_id,quote_time_server,server_utc_offset_s,timestamp_utc_resolution_ms,session_state"
#define P912_AUDIT_HEADER "timestamp_utc,session_id,event,symbol,detail"

string P912_SYMBOLS[P912_NUM_SYMBOLS] = {"US500.cash", "US100.cash"};

//--- per-symbol state
struct P912SymbolState
  {
   bool              available;
   int               digits;
   double            point;
   long              seen_msc;         // time_msc of the last tick evaluated
   double            seen_bid;
   double            seen_ask;
   datetime          last_recorded_gmt;
   bool              feed_stale;
   bool              stale_reject_logged;
   bool              unavailable_logged;
   string            last_reject_reason;
   int               session_state;    // -1 unknown, 0 closed, 1 open (schedule-based)
   long              rows;
   long              rej_invalid;
   long              rej_stale;
  };

P912SymbolState g_state[P912_NUM_SYMBOLS];

string   g_session_id      = "";
int      g_csv             = INVALID_HANDLE;
int      g_audit           = INVALID_HANDLE;
int      g_csv_day         = 0;
string   g_csv_name        = "";
string   g_audit_name      = "";
int      g_connected       = -1;   // -1 unknown, 0 no, 1 yes
int      g_server_ok       = -1;   // -1 unknown, 0 mismatch, 1 ok
long     g_server_offset_s = 0;
bool     g_offset_known    = false;
double   g_lock_token      = 0.0;
bool     g_lock_held       = false;
bool     g_dirty           = false;
ulong    g_last_flush_us   = 0;
datetime g_last_heartbeat  = 0;
datetime g_last_housekeep  = 0;

//+------------------------------------------------------------------+
//| Formatting helpers (mirrored in p912_quotes.py)                  |
//+------------------------------------------------------------------+
string OffsetSuffix(const long offset_s)
  {
   string sign = (offset_s < 0) ? "-" : "+";
   long a = (offset_s < 0) ? -offset_s : offset_s;
   return StringFormat("%s%02d:%02d", sign, (int)(a / 3600), (int)((a % 3600) / 60));
  }

string IsoUtcSeconds(const datetime t)
  {
   MqlDateTime d;
   TimeToStruct(t, d);
   return StringFormat("%04d-%02d-%02dT%02d:%02d:%02dZ", d.year, d.mon, d.day, d.hour, d.min, d.sec);
  }

string IsoMillisWithSuffix(const long ms, const string suffix)
  {
   datetime s = (datetime)(ms / 1000);
   int frac = (int)(ms % 1000);
   MqlDateTime d;
   TimeToStruct(s, d);
   return StringFormat("%04d-%02d-%02dT%02d:%02d:%02d.%03d%s", d.year, d.mon, d.day, d.hour, d.min, d.sec, frac, suffix);
  }

string IsoLocalSeconds(const datetime loc, const long offset_s)
  {
   MqlDateTime d;
   TimeToStruct(loc, d);
   return StringFormat("%04d-%02d-%02dT%02d:%02d:%02d%s", d.year, d.mon, d.day, d.hour, d.min, d.sec, OffsetSuffix(offset_s));
  }

int UtcDayKey(const datetime t)
  {
   MqlDateTime d;
   TimeToStruct(t, d);
   return d.year * 10000 + d.mon * 100 + d.day;
  }

// RFC 4180 escaping for one field.
string CsvField(const string s)
  {
   bool needs = (StringFind(s, ",") >= 0 || StringFind(s, "\"") >= 0 ||
                 StringFind(s, "\n") >= 0 || StringFind(s, "\r") >= 0);
   if(!needs)
      return s;
   string e = s;
   StringReplace(e, "\"", "\"\"");
   return "\"" + e + "\"";
  }

long RoundToQuarterHour(const long secs)
  {
   return (long)MathRound((double)secs / 900.0) * 900;
  }

string SessionStateName(const int s)
  {
   if(s == 1)
      return "OPEN";
   if(s == 0)
      return "CLOSED";
   return "UNKNOWN";
  }

//+------------------------------------------------------------------+
//| Quote validation (mirrored in p912_quotes.py)                    |
//| Returns "" when valid, otherwise a rejection reason code.        |
//+------------------------------------------------------------------+
string QuoteRejectReason(const double bid, const double ask, const long time_msc)
  {
   if(!MathIsValidNumber(bid) || !MathIsValidNumber(ask))
      return "NON_FINITE";
   if(bid <= 0.0)
      return "BID_NOT_POSITIVE";
   if(ask <= 0.0)
      return "ASK_NOT_POSITIVE";
   if(ask < bid)
      return "CROSSED_ASK_BELOW_BID";
   if(time_msc <= 0)
      return "NO_QUOTE_TIME";
   return "";
  }

//+------------------------------------------------------------------+
//| Audit log                                                        |
//+------------------------------------------------------------------+
void Audit(const string evt, const string symbol, const string detail)
  {
   string line = IsoUtcSeconds(TimeGMT()) + "," + CsvField(g_session_id) + "," + CsvField(evt) + "," +
                 CsvField(symbol) + "," + CsvField(detail);
   Print("P912 ", evt, " ", symbol, " ", detail);
   if(g_audit != INVALID_HANDLE)
     {
      FileWriteString(g_audit, line + "\n");
      FileFlush(g_audit);
     }
  }

//+------------------------------------------------------------------+
//| Files: never overwrite an existing file                          |
//+------------------------------------------------------------------+
string UniqueFileName(const string base, const string ext)
  {
   string name = base + ext;
   if(!FileIsExist(name))
      return name;
   for(int i = 1; i < 1000; i++)
     {
      name = base + "_" + IntegerToString(i) + ext;
      if(!FileIsExist(name))
         return name;
     }
   return "";
  }

int OpenNewFile(const string base, const string ext, const string header, string &opened_name)
  {
   opened_name = UniqueFileName(base, ext);
   if(opened_name == "")
      return INVALID_HANDLE;
   int h = FileOpen(opened_name, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_SHARE_READ);
   if(h == INVALID_HANDLE)
      return INVALID_HANDLE;
   FileWriteString(h, header + "\n");
   FileFlush(h);
   return h;
  }

bool EnsureCsvForDay(const datetime gmt)
  {
   int day = UtcDayKey(gmt);
   if(g_csv != INVALID_HANDLE && day == g_csv_day)
      return true;
   if(g_csv != INVALID_HANDLE)
     {
      FileFlush(g_csv);
      FileClose(g_csv);
      g_csv = INVALID_HANDLE;
      Audit("CSV_ROTATED", "", "closed " + g_csv_name + " at UTC day change");
     }
   string base = P912_DIR + "p912_quotes_" + g_session_id + "_" + IntegerToString(day);
   string name = "";
   g_csv = OpenNewFile(base, ".csv", P912_CSV_HEADER, name);
   if(g_csv == INVALID_HANDLE)
     {
      Audit("ERROR", "", "cannot open CSV " + base + ".csv err=" + IntegerToString(GetLastError()));
      return false;
     }
   g_csv_day = day;
   g_csv_name = name;
   g_last_flush_us = GetMicrosecondCount();
   Audit("CSV_OPENED", "", "MQL5\\Files\\" + name);
   return true;
  }

void FlushIfDue(const bool force)
  {
   if(g_csv == INVALID_HANDLE || !g_dirty)
      return;
   ulong now = GetMicrosecondCount();
   if(force || now - g_last_flush_us >= (ulong)InpFlushMs * 1000)
     {
      FileFlush(g_csv);
      g_last_flush_us = now;
      g_dirty = false;
     }
  }

//+------------------------------------------------------------------+
//| Single-instance lock via terminal global variables               |
//+------------------------------------------------------------------+
bool AcquireLock()
  {
   g_lock_token = (double)(GetMicrosecondCount() % 1000000000) + 1.0;
   if(!GlobalVariableCheck(P912_LOCK_GV))
      GlobalVariableTemp(P912_LOCK_GV);
   double current = GlobalVariableGet(P912_LOCK_GV);
   if(current == 0.0)
      return GlobalVariableSetOnCondition(P912_LOCK_GV, g_lock_token, 0.0);
   double hb = GlobalVariableCheck(P912_HB_GV) ? GlobalVariableGet(P912_HB_GV) : 0.0;
   if((double)TimeGMT() - hb > (double)P912_LOCK_STALE_S)
      return GlobalVariableSetOnCondition(P912_LOCK_GV, g_lock_token, current);
   return false;
  }

void TouchLockHeartbeat()
  {
   if(!g_lock_held)
      return;
   if(!GlobalVariableCheck(P912_HB_GV))
      GlobalVariableTemp(P912_HB_GV);
   GlobalVariableSet(P912_HB_GV, (double)TimeGMT());
  }

void ReleaseLock()
  {
   if(!g_lock_held)
      return;
   if(GlobalVariableCheck(P912_LOCK_GV) && GlobalVariableGet(P912_LOCK_GV) == g_lock_token)
     {
      GlobalVariableDel(P912_LOCK_GV);
      GlobalVariableDel(P912_HB_GV);
     }
   g_lock_held = false;
  }

//+------------------------------------------------------------------+
//| Symbol / session / clock checks (read-only)                      |
//+------------------------------------------------------------------+
bool CheckSymbol(const int i)
  {
   string sym = P912_SYMBOLS[i];
   bool is_custom = false;
   if(!SymbolExist(sym, is_custom))
     {
      Audit("SYMBOL_NOT_FOUND", sym, "symbol does not exist on this server; not recording it");
      return false;
     }
   if(is_custom)
     {
      Audit("SYMBOL_REFUSED", sym, "custom symbol; only broker symbols are recorded");
      return false;
     }
   if(SymbolInfoInteger(sym, SYMBOL_SELECT) == 0)
     {
      Audit("SYMBOL_NOT_IN_MARKET_WATCH", sym, "add it to Market Watch; recorder does not change Market Watch");
      return false;
     }
   int digits = (int)SymbolInfoInteger(sym, SYMBOL_DIGITS);
   double point = SymbolInfoDouble(sym, SYMBOL_POINT);
   if(g_state[i].available && (digits != g_state[i].digits || point != g_state[i].point))
      Audit("SYMBOL_SPEC_CHANGED", sym, "digits=" + IntegerToString(digits) + " point=" + DoubleToString(point, 10));
   g_state[i].digits = digits;
   g_state[i].point = point;
   if(!g_state[i].available)
      Audit("SYMBOL_OK", sym, "digits=" + IntegerToString(digits) + " point=" + DoubleToString(point, 10));
   return true;
  }

// Schedule-based quote session state in server time. Holidays are not
// reflected in the schedule; those show up as FEED_STALE instead.
int QuoteSessionState(const string sym, const datetime server_now)
  {
   MqlDateTime d;
   TimeToStruct(server_now, d);
   long secs = (long)d.hour * 3600 + (long)d.min * 60 + (long)d.sec;
   datetime from = 0, to = 0;
   bool any_today = false;
   for(uint k = 0; k < 16; k++)
     {
      if(!SymbolInfoSessionQuote(sym, (ENUM_DAY_OF_WEEK)d.day_of_week, k, from, to))
         break;
      any_today = true;
      long f = (long)from;
      long t = (long)to;
      if(t <= f)
         t += 86400;
      if(secs >= f && secs < t)
         return 1;
     }
   if(any_today)
      return 0;
   for(int dow = 0; dow < 7; dow++)
     {
      if(SymbolInfoSessionQuote(sym, (ENUM_DAY_OF_WEEK)dow, 0, from, to))
         return 0;
     }
   return -1;
  }

void UpdateServerOffset()
  {
   long off = RoundToQuarterHour((long)TimeTradeServer() - (long)TimeGMT());
   if(!g_offset_known || off != g_server_offset_s)
     {
      Audit(g_offset_known ? "SERVER_UTC_OFFSET_CHANGED" : "SERVER_UTC_OFFSET", "",
            "offset_s=" + IntegerToString(off) + " (estimated as TimeTradeServer-TimeGMT, rounded to 15 min)");
      g_server_offset_s = off;
      g_offset_known = true;
     }
  }

bool ServerAllowed()
  {
   if(g_server_ok == 1)
      return true;
   string server = AccountInfoString(ACCOUNT_SERVER);
   if(server == "")
      return false;
   int ok = (StringFind(server, InpRequiredServerPrefix) == 0) ? 1 : 0;
   if(ok != g_server_ok)
     {
      if(ok == 1)
         Audit("SERVER_OK", "", "trade_server=" + server);
      else
         Audit("SERVER_MISMATCH", "", "trade_server=" + server + " does not start with '" +
               InpRequiredServerPrefix + "'; not recording");
     }
   g_server_ok = ok;
   return ok == 1;
  }

//+------------------------------------------------------------------+
//| Polling                                                          |
//+------------------------------------------------------------------+
void PollSymbol(const int i, const datetime gmt, const datetime loc, const long local_off)
  {
   string sym = P912_SYMBOLS[i];
   if(!g_state[i].available)
      return;
   MqlTick t;
   if(!SymbolInfoTick(sym, t))
     {
      if(!g_state[i].unavailable_logged)
         Audit("TICK_UNAVAILABLE", sym, "SymbolInfoTick failed err=" + IntegerToString(GetLastError()));
      g_state[i].unavailable_logged = true;
      return;
     }
   g_state[i].unavailable_logged = false;

   bool is_new = (t.time_msc > g_state[i].seen_msc) ||
                 (t.time_msc == g_state[i].seen_msc && (t.bid != g_state[i].seen_bid || t.ask != g_state[i].seen_ask));
   if(!is_new)
      return;
   g_state[i].seen_msc = t.time_msc;
   g_state[i].seen_bid = t.bid;
   g_state[i].seen_ask = t.ask;

   string reason = QuoteRejectReason(t.bid, t.ask, t.time_msc);
   if(reason != "")
     {
      g_state[i].rej_invalid++;
      if(reason != g_state[i].last_reject_reason)
         Audit("QUOTE_REJECTED", sym, reason + " bid=" + DoubleToString(t.bid, 10) + " ask=" + DoubleToString(t.ask, 10));
      g_state[i].last_reject_reason = reason;
      return;
     }

   long quote_utc_ms = t.time_msc - g_server_offset_s * 1000;
   long now_utc_ms = (long)gmt * 1000;
   long age_ms = now_utc_ms - quote_utc_ms;
   if(age_ms > (long)InpStaleSeconds * 1000)
     {
      g_state[i].rej_stale++;
      if(!g_state[i].stale_reject_logged)
         Audit("QUOTE_NOT_RECORDED_STALE", sym, "quote_age_ms=" + IntegerToString(age_ms) +
               " quote_time_utc=" + IsoMillisWithSuffix(quote_utc_ms, "Z"));
      g_state[i].stale_reject_logged = true;
      return;
     }

   if(!EnsureCsvForDay(gmt))
      return;

   int dg = g_state[i].digits;
   string row = IsoUtcSeconds(gmt) + "," +
                IsoLocalSeconds(loc, local_off) + "," +
                CsvField(sym) + "," +
                DoubleToString(t.bid, dg) + "," +
                DoubleToString(t.ask, dg) + "," +
                DoubleToString(t.ask - t.bid, dg) + "," +
                IntegerToString(dg) + "," +
                DoubleToString(g_state[i].point, dg) + "," +
                IsoMillisWithSuffix(quote_utc_ms, "Z") + "," +
                IntegerToString(age_ms) + "," +
                "CONNECTED," +
                CsvField(g_session_id) + "," +
                IsoMillisWithSuffix(t.time_msc, OffsetSuffix(g_server_offset_s)) + "," +
                IntegerToString(g_server_offset_s) + "," +
                IntegerToString(P912_TS_RESOLUTION_MS) + "," +
                SessionStateName(g_state[i].session_state);
   FileWriteString(g_csv, row + "\n");
   g_dirty = true;

   g_state[i].rows++;
   g_state[i].last_reject_reason = "";
   g_state[i].stale_reject_logged = false;
   g_state[i].last_recorded_gmt = gmt;
   if(g_state[i].feed_stale)
     {
      g_state[i].feed_stale = false;
      Audit("FEED_RESUMED", sym, "valid quote recorded again");
     }
  }

void Housekeeping(const datetime gmt, const bool connected)
  {
   TouchLockHeartbeat();
   datetime server_now = TimeTradeServer();
   for(int i = 0; i < P912_NUM_SYMBOLS; i++)
     {
      if(!g_state[i].available)
         continue;
      int s = QuoteSessionState(P912_SYMBOLS[i], server_now);
      if(s != g_state[i].session_state)
        {
         Audit("SESSION_STATE", P912_SYMBOLS[i], SessionStateName(s) + " (from symbol quote-session schedule)");
         g_state[i].session_state = s;
        }
      if(connected && !g_state[i].feed_stale &&
         (long)gmt - (long)g_state[i].last_recorded_gmt > (long)InpStaleSeconds)
        {
         g_state[i].feed_stale = true;
         Audit("FEED_STALE", P912_SYMBOLS[i], "no valid quote recorded for >" + IntegerToString(InpStaleSeconds) +
               "s; schedule session=" + SessionStateName(s));
        }
     }

   if((long)gmt - (long)g_last_heartbeat >= (long)InpHeartbeatSeconds)
     {
      g_last_heartbeat = gmt;
      string detail = "connected=" + IntegerToString(connected ? 1 : 0);
      for(int i = 0; i < P912_NUM_SYMBOLS; i++)
        {
         if(!g_state[i].available)
            g_state[i].available = CheckSymbol(i);
         else
            CheckSymbol(i);
         detail += StringFormat(" | %s avail=%d rows=%I64d rej_invalid=%I64d rej_stale=%I64d",
                                P912_SYMBOLS[i], g_state[i].available ? 1 : 0,
                                g_state[i].rows, g_state[i].rej_invalid, g_state[i].rej_stale);
        }
      Audit("HEARTBEAT", "", detail);
     }
  }

void Poll()
  {
   datetime gmt = TimeGMT();
   long local_off = RoundToQuarterHour((long)TimeLocal() - (long)gmt);
   datetime loc = (datetime)((long)gmt + local_off);
   int connected = (TerminalInfoInteger(TERMINAL_CONNECTED) != 0) ? 1 : 0;

   if(connected != g_connected)
     {
      if(g_connected == -1)
         Audit(connected == 1 ? "CONNECTION_INITIAL_CONNECTED" : "CONNECTION_INITIAL_DISCONNECTED", "", "");
      else if(connected == 1)
         Audit("RECONNECTED", "", "resuming; pre-disconnect quotes are not re-recorded");
      else
         Audit("DISCONNECTED", "", "no rows are written while disconnected");
      g_connected = connected;
     }

   UpdateServerOffset();

   if((long)gmt != (long)g_last_housekeep)
     {
      g_last_housekeep = gmt;
      Housekeeping(gmt, connected == 1);
     }

   if(connected == 1 && ServerAllowed())
     {
      for(int i = 0; i < P912_NUM_SYMBOLS; i++)
         PollSymbol(i, gmt, loc, local_off);
     }
   FlushIfDue(false);
  }

string DeinitReasonText(const int reason)
  {
   switch(reason)
     {
      case REASON_PROGRAM:
         return "PROGRAM";
      case REASON_REMOVE:
         return "REMOVED_FROM_CHART";
      case REASON_RECOMPILE:
         return "RECOMPILED";
      case REASON_CHARTCHANGE:
         return "CHART_SYMBOL_OR_PERIOD_CHANGED";
      case REASON_CHARTCLOSE:
         return "CHART_CLOSED";
      case REASON_PARAMETERS:
         return "INPUTS_CHANGED";
      case REASON_ACCOUNT:
         return "ACCOUNT_CHANGED";
      case REASON_TEMPLATE:
         return "TEMPLATE_APPLIED";
      case REASON_INITFAILED:
         return "INIT_FAILED";
      case REASON_CLOSE:
         return "TERMINAL_CLOSED";
     }
   return "OTHER";
  }

//+------------------------------------------------------------------+
//| Event handlers                                                   |
//+------------------------------------------------------------------+
int OnInit()
  {
   MathSrand((uint)(GetMicrosecondCount() % 2147483647));
   MqlDateTime d;
   TimeToStruct(TimeGMT(), d);
   g_session_id = StringFormat("%04d%02d%02dT%02d%02d%02dZ-%04X", d.year, d.mon, d.day, d.hour, d.min, d.sec,
                               MathRand() & 0xFFFF);

   FolderCreate("Aurum");
   FolderCreate("Aurum\\P912");
   g_audit = OpenNewFile(P912_DIR + "p912_audit_" + g_session_id, ".csv", P912_AUDIT_HEADER, g_audit_name);
   if(g_audit == INVALID_HANDLE)
     {
      Print("P912 ERROR cannot open audit log in MQL5\\Files\\", P912_DIR, " err=", GetLastError());
      return INIT_FAILED;
     }

   if(InpTimerMs < 50 || InpTimerMs > 5000 || InpStaleSeconds < 1 || InpHeartbeatSeconds < 5 || InpFlushMs < 0)
     {
      Audit("STARTUP_REFUSED", "", "input out of range");
      FileClose(g_audit);
      g_audit = INVALID_HANDLE;
      return INIT_PARAMETERS_INCORRECT;
     }

   if(!AcquireLock())
     {
      Audit("DUPLICATE_INSTANCE_REFUSED", "", "another P912 recorder is running in this terminal");
      FileClose(g_audit);
      g_audit = INVALID_HANDLE;
      return INIT_FAILED;
     }
   g_lock_held = true;
   TouchLockHeartbeat();

   Audit("STARTUP", "", "version=" + P912_RECORDER_VERSION + " chart=" + _Symbol +
         " data_path=" + TerminalInfoString(TERMINAL_DATA_PATH) +
         " output=MQL5\\Files\\" + P912_DIR +
         " build=" + IntegerToString(TerminalInfoInteger(TERMINAL_BUILD)));
   Audit("CLOCKS", "", "TimeGMT=" + IsoUtcSeconds(TimeGMT()) +
         " TimeLocal=" + TimeToString(TimeLocal(), TIME_DATE | TIME_SECONDS) +
         " TimeTradeServer=" + TimeToString(TimeTradeServer(), TIME_DATE | TIME_SECONDS) +
         " timestamp_utc_resolution_ms=" + IntegerToString(P912_TS_RESOLUTION_MS));
   Audit("TRADE_PERMISSION_INFO", "", "mql_trade_allowed=" + IntegerToString(MQLInfoInteger(MQL_TRADE_ALLOWED)) +
         " (informational; this program never trades, 0 is expected and recommended)");

   for(int i = 0; i < P912_NUM_SYMBOLS; i++)
     {
      g_state[i].available = false;
      g_state[i].digits = 0;
      g_state[i].point = 0.0;
      g_state[i].seen_msc = 0;
      g_state[i].seen_bid = 0.0;
      g_state[i].seen_ask = 0.0;
      g_state[i].last_recorded_gmt = TimeGMT();
      g_state[i].feed_stale = false;
      g_state[i].stale_reject_logged = false;
      g_state[i].unavailable_logged = false;
      g_state[i].last_reject_reason = "";
      g_state[i].session_state = -2;
      g_state[i].rows = 0;
      g_state[i].rej_invalid = 0;
      g_state[i].rej_stale = 0;
      g_state[i].available = CheckSymbol(i);
     }
   g_last_heartbeat = TimeGMT();

   if(!EventSetMillisecondTimer(InpTimerMs))
     {
      Audit("STARTUP_REFUSED", "", "EventSetMillisecondTimer failed err=" + IntegerToString(GetLastError()));
      ReleaseLock();
      FileClose(g_audit);
      g_audit = INVALID_HANDLE;
      return INIT_FAILED;
     }
   Poll();
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   FlushIfDue(true);
   string detail = "reason=" + DeinitReasonText(reason);
   for(int i = 0; i < P912_NUM_SYMBOLS; i++)
      detail += StringFormat(" | %s rows=%I64d rej_invalid=%I64d rej_stale=%I64d",
                             P912_SYMBOLS[i], g_state[i].rows, g_state[i].rej_invalid, g_state[i].rej_stale);
   if(g_audit != INVALID_HANDLE)
      Audit("SHUTDOWN", "", detail);
   if(g_csv != INVALID_HANDLE)
     {
      FileFlush(g_csv);
      FileClose(g_csv);
      g_csv = INVALID_HANDLE;
     }
   ReleaseLock();
   if(g_audit != INVALID_HANDLE)
     {
      FileFlush(g_audit);
      FileClose(g_audit);
      g_audit = INVALID_HANDLE;
     }
  }

void OnTimer()
  {
   Poll();
  }

void OnTick()
  {
   Poll();
  }
//+------------------------------------------------------------------+
