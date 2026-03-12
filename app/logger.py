import logging
import structlog
import sys
import traceback
import os

from asgi_correlation_id import correlation_id


def add_correlation_id(logger, log_method, event_dict):
    """Add request correlation ID to log event"""
    cid = correlation_id.get()
    if cid:
        event_dict["correlation_id"] = cid
    return event_dict


def extract_from_exception(logger, log_method, event_dict):
    """
    Extract useful metadata (exc_message, line) from exception info if present.
    Apps 'exc_message' 'exc_lineno', 'exc_func_name' to event_dict.
    """
    exc_info = event_dict.get("exc_info")
    if exc_info:
        # exc_info can be True (get from sys.exc_info), or an exception instance, or a tuple
        
        if exc_info is True:
            exc_info = sys.exc_info()
        
        if isinstance(exc_info, BaseException):
            # If it's an exception instance
            tb = traceback.extract_tb(exc_info.__traceback__)
        elif isinstance(exc_info, tuple) and len(exc_info) == 3:
            # If it's a tuple (type, value, traceback)
            tb = traceback.extract_tb(exc_info[2])
        else:
            # Fallback or invalid
            tb = None

        if tb:
            # Build exception function list
            # We combine callers (from stack) and the traceback (from error down)
            # to handle cases where exception is caught immediately (traceback is short).
            
            raw_tb = None
            if isinstance(exc_info, BaseException):
                raw_tb = exc_info.__traceback__
            elif isinstance(exc_info, tuple) and len(exc_info) >= 3:
                raw_tb = exc_info[2]

            full_stack = []
            
            # 1. Walk up the stack from the start of the traceback
            if raw_tb:
                f = raw_tb.tb_frame.f_back
                while f:
                    # Insert at beginning to maintain 'caller -> callee' order
                    full_stack.insert(0, {"name": f.f_code.co_name, "lineno": f.f_lineno, "filename": f.f_code.co_filename})
                    f = f.f_back
            
            # 2. Add the traceback frames
            for x in tb:
                full_stack.append({"name": x.name, "lineno": x.lineno, "filename": x.filename})

            # Filter stack to show only frames after 'async_wrapper'
            filtered_stack = []
            found_wrapper = False
            for item in full_stack:
                if found_wrapper:
                    filtered_stack.append(item)
                elif item["name"] == "async_wrapper":
                    found_wrapper = True
            
            # If we found the wrapper, use the filtered list. 
            # If we didn't (e.g. different call path), stick with full_stack.
            stack_to_render = filtered_stack if found_wrapper else full_stack

            function_list = ""
            for item in stack_to_render:
                fname = os.path.basename(item['filename'])
                function_list += f"[{fname}] {item['name']} [Line {item['lineno']}] -> "
                
            event_dict["exception_function_list"] = function_list

        # Also extract exception message
        exc_value = None
        if isinstance(exc_info, BaseException):
            exc_value = exc_info
        elif isinstance(exc_info, tuple) and len(exc_info) >= 2:
            exc_value = exc_info[1]
            
        if exc_value:
             event_dict["exc_message"] = f"{type(exc_value).__name__}: {str(exc_value)}"
            
    return event_dict


def configure_logging(log_level: str):
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        add_correlation_id,
        extract_from_exception,
        structlog.processors.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.CallsiteParameterAdder(
            {
                structlog.processors.CallsiteParameter.FILENAME,
                structlog.processors.CallsiteParameter.FUNC_NAME,
                structlog.processors.CallsiteParameter.LINENO,
            }
        ),
    ]

    structlog.configure(
        processors=shared_processors + [
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configure standard logging to use structlog
    # Define processors based on environment once
    if sys.stderr.isatty():
        # Dev / Console mode: No structured tracebacks, use ConsoleRenderer
        formatter_processors = [
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.format_exc_info,
            structlog.dev.ConsoleRenderer(),
        ]
    else:
        # Prod / JSON mode: Structured tracebacks, use JSONRenderer
        formatter_processors = [
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ]

    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=formatter_processors,
    )

    handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    
    root_logger = logging.getLogger()
    root_logger.handlers = [] # clear existing handlers
    
    # Only add the handler if we aren't dropping everything (though dropping in processor is safer for logic)
    # Actually if we use DropEvent, we can still attach the handler, it just won't emit.
    root_logger.addHandler(handler)
    root_logger.setLevel(log_level)
