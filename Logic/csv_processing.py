from pathlib import Path
import pandas as pd
from termcolor import colored
from datetime import datetime


# ============================================================
# FILE SELECTION
# ============================================================

# Show available CSV files and return the user-selected path. ONLY FOR USE IN CONSOLE. DO NOT CALL IF USING GUI
def file_find_select():
    # Return the CSV path chosen from the files in the console tool's fixed folder.

    # Initialise lists for storing file names and paths
    file_name_lst = []
    file_lst = []

    print("")
    folder = Path("/Users/teosmith/Desktop/CSV_for_Backtesting")
    print(f"[DEBUG][csv] Searching console CSV folder: {folder}")

    # Find all CSV files in the specified folder
    for file in folder.glob("*.csv"):
        file_name_lst.append(file.name)
        file_lst.append(file)
    print(f"[DEBUG][csv] Found {len(file_lst)} CSV file(s): {file_name_lst}")

    # Display the available CSV files to the user
    for i in range(0, len(file_lst)):
        file_choice_txt = colored(
            ("Option " + str(i + 1) + " = " + str(file_name_lst[i])),
            "magenta",
            attrs=["bold"],
        )
        print(file_choice_txt)

    # Get the user's file selection
    file_choice = int(input("Enter CSV option : "))
    print("")
    print(f"[DEBUG][csv] User selected option {file_choice}; resolved path={file_lst[file_choice - 1]}")

    return file_lst[file_choice - 1]


# ============================================================
# CSV PROCESSING CLASS
# ============================================================

class ProcessCSV:

    def __init__(self, file):
        # Validate the file first so later methods know its column positions and date format.

        # Store the selected CSV file
        self.file = file
        print(f"[DEBUG][csv] Initializing ProcessCSV for path={self.file!r}")

        # Validate the CSV and identify the locations of required columns
        self.opens_loc, self.closes_loc, self.date_loc, self.descendingcsv, self.lows_loc, self.highs_loc, self.date_format, self.fatalerror = self.validate_csv()

        # Determine the earliest and latest years available in the CSV
        self.min_year, self.max_year = self.year_range()
        print(f"[DEBUG][csv] CSV metadata ready: fatalerror={self.fatalerror}, date_format={self.date_format!r}, descending={self.descendingcsv}, available_years={self.min_year}-{self.max_year}")

        # Initialise lists for storing the loaded price data
        self.dates = []
        self.opens = []
        self.closes = []
        self.highs = []
        self.lows = []


    # ========================================================
    # YEAR RANGE
    # ========================================================

    # Return the minimum and maximum year available in the selected CSV.
    def year_range(self):
        # Read the date column identified during validation and return its minimum/maximum year.

        max_year = 0
        min_year = 0

        # Read through the CSV to identify the earliest and latest years
        with open(self.file, "r") as f:
            f.readline()

            # Initialise the minimum year using the first data row
            min_year = int((((f.readline().strip("\n")).split(",")[self.date_loc]).split("-"))[0])

            # Iterate through the remaining rows to find the year range
            for line in f:
                year = int((((line.strip("\n")).split(",")[self.date_loc]).split("-"))[0])

                if year < min_year:
                    min_year = year

                if year > max_year:
                    max_year = year

        print(f"[DEBUG][csv] Year scan complete for {self.file!r}: min_year={min_year}, max_year={max_year}")
        return min_year, max_year


    # ========================================================
    # LOAD PRICE DATA
    # ========================================================

    # Load only the requested date window and save matching price data as instance attributes.
    def load_price_data(self, starting_year, ending_year):
        # Fill the instance's date and OHLC lists with rows in the requested year window.

        # Reset the data lists before loading a new date range
        self.dates = []
        self.opens = []
        self.closes = []
        self.highs = []
        self.lows = []

        print(f"[DEBUG][csv] Loading OHLC rows for requested years {starting_year}-{ending_year} from {self.file!r}; descending={self.descendingcsv}")

        start = False

        # Convert years to strings for comparison with CSV dates
        starting_year = str(starting_year)
        ending_year = str(int(ending_year) + 1)

        with open(self.file, "r") as f:
            f.readline()

            # ------------------------------------------------
            # ASCENDING CSV
            # ------------------------------------------------

            if self.descendingcsv == False:

                for line in f:
                    line = line.split(",")
                    date = (line[self.date_loc].split("-"))

                    if len(date) == 3 and date[0] == starting_year:
                        # tells the code to begin appending the closes etc, to the variables as the selected year has passed
                        start = True

                    if len(date) == 3 and date[0] == str(int(ending_year) + 1):
                        # stops appending variables
                        start = False

                    # Append price data once the selected starting year has been reached
                    if start == True:
                        self.dates.append(line[self.date_loc])
                        self.opens.append(float(line[self.opens_loc]))
                        self.closes.append(float(line[self.closes_loc]))
                        self.highs.append(float(line[self.highs_loc]))
                        self.lows.append(float(line[self.lows_loc]))

            # ------------------------------------------------
            # DESCENDING CSV
            # ------------------------------------------------

            else:

                # Read all rows into a list so they can be processed in reverse order
                row = []

                for line in f:
                    split = line.split(",")
                    row.append(split)

                # Iterate through the rows in reverse chronological order
                for line in reversed(row):
                    date = (line[self.date_loc]).split("-")

                    if len(date) == 3 and date[0] == starting_year:
                        # tells the code to begin appending the closes etc, to the variables as the selected year has passed
                        start = True

                    if len(date) == 3 and date[0] == str(int(ending_year) + 1):
                        # stops appending variables
                        start = False

                    # Append price data once the selected starting year has been reached
                    if start == True:
                        self.dates.append((line[self.date_loc]))
                        self.opens.append(float(line[self.opens_loc]))
                        self.closes.append(float(line[self.closes_loc]))
                        self.highs.append(float(line[self.highs_loc]))
                        self.lows.append(float(line[self.lows_loc]))

        print(f"[DEBUG][csv] Price-window load complete: rows={len(self.dates)}, opens={len(self.opens)}, closes={len(self.closes)}, highs={len(self.highs)}, lows={len(self.lows)}, first_date={self.dates[0] if self.dates else None!r}, last_date={self.dates[-1] if self.dates else None!r}")


    # ========================================================
    # CSV VALIDATION
    # ========================================================

    # Validate the csv, raising errors if invalid data is found
    # Call before doing anything else
    def validate_csv(self):
        # Find required column indices, infer the date format/order, and return that metadata.

        # ----------------------------------------------------
        # LOAD CSV INFORMATION
        # ----------------------------------------------------

        df = pd.read_csv(self.file)
        row_count = len(df)  #length of file exluding the header row
        print(f"[DEBUG][csv] Validating CSV structure: path={self.file!r}, data_rows={row_count}, headers={list(df.columns)}")

        # ----------------------------------------------------
        # IDENTIFY REQUIRED COLUMN HEADERS
        # ----------------------------------------------------

        # Finds out if all the headers are there, and where each header is located

        possbile_column_names = { #dictionary of all realistic column headers
        "0": ["date", "dates", "timestamp", "time", "datetime", "dt", "day", "date/time"],
        "1": ["open", "openprice", "open_price", "opening", "open price", "open_p"],
        "2": ["high", "highprice", "high_price", "max", "maximum", "high price", "high_p"],
        "3": ["low", "lowprice", "low_price", "min", "minimum", "low price", "low_p"],
        "4": ["close", "closeprice", "close_price", "closing", "adj close", "adjusted close", "close price", "close_p", "adj_close"]
        }

        # Store the column locations for date, open, high, low and close
        header_locations = ["","","","",""]

        with open(self.file, "r") as f:

            column = 0
            f_line = (f.readline().strip("\n")).split(",")

            # Match each CSV header against the possible column names
            for header in f_line:
                for col_key in possbile_column_names:
                    if header.lower() in possbile_column_names[col_key]:
                        header_locations[int(col_key)] = column

                column += 1

            # Check that all required headers have been assigned a location
            if "" in header_locations:
                self.fatalerror = True #ensures no other programs can be run until this value is changed to false
                print(f"[DEBUG][csv] Fatal validation error: required OHLC/date header not found; detected column positions={header_locations}, available headers={f_line}")
            else:
                self.fatalerror = False

            # Assign the identified column locations to their respective variables
            date_loc,opens_loc,highs_loc,lows_loc,closes_loc = header_locations[0],header_locations[1],header_locations[2],header_locations[3],header_locations[4]
            print(f"[DEBUG][csv] Required columns mapped to positions: date={date_loc}, open={opens_loc}, high={highs_loc}, low={lows_loc}, close={closes_loc}")


            # ------------------------------------------------
            # IDENTIFY DATE FORMAT
            # ------------------------------------------------

            # Find the character separating the day, month and year (/,-...)
            for ch in f.readline().strip("\n").split(",")[date_loc].strip(" "):
                if not ch.isdigit():
                    split_ch = ch
            #check the format of the dates (dd/mm/yyyy)

            date = f.readline().strip("\n").split(",")[date_loc].split(split_ch)

            #find a date with 1 data typer greater than 12 (which is also less than 4 long) (must be the days if its greater than 12)
            while not(any(int(data)>13 and len(data) <4 for data in date)):
                date = f.readline().strip("\n").split(",")[date_loc].split(split_ch)

            # Identify the positions of the day, month and year
            print(f"[DEBUG][csv] Sample date components used to infer format: {date}")
            for i in range(3):
                if len(date[i]) > 3:
                    year = i
                elif int(date[i]) >12:
                    day = i

            remaining = {1,2,3} - {day,year} #find the location of the day,month and year

            month = remaining.pop()


            # Build the date format string using the identified positions
            format_list = ["","",""]
            format_list[day] = "%d"
            format_list[month] = "%m"
            format_list[year] = "%Y"

            format = split_ch.join(format_list)     #format of the date
            print(f"[DEBUG][csv] Inferred date format={format!r} using separator={split_ch!r}")


            # ------------------------------------------------
            # CHECK DATE ORDERING
            # ------------------------------------------------

            #check every 10th line is chronological and then if its ascending and decsinding

            prev_date = datetime.strptime(f.readline().strip("\n").split(",")[date_loc],format).date()

            # Compare dates at regular intervals to determine CSV ordering
            for i in range(0,row_count-10,10):

                current_line = f.readline().strip("\n").split(",")[date_loc]
                current_date = datetime.strptime(current_line, format).date()

                if current_date < prev_date:
                    descending_csv = True
                    print(f"[DEBUG][csv] Date-order sample is descending at comparison {i}: previous={prev_date}, current={current_date}")
                elif current_date > prev_date:
                    descending_csv = False
                    print(f"[DEBUG][csv] Date-order sample is ascending at comparison {i}: previous={prev_date}, current={current_date}")
                else:
                    self.fatalerror = True
                    print(f"[DEBUG][csv] Fatal validation error: sampled dates are equal and ordering cannot be inferred; date={current_date}, comparison={i}")

                prev_date = current_date


        # Return the column locations and CSV ordering information
        print(f"[DEBUG][csv] Validation complete: fatalerror={self.fatalerror}, descending={descending_csv}, date_format={format!r}, data_rows={row_count}")
        return  opens_loc, closes_loc, date_loc, descending_csv, lows_loc, highs_loc, format, self.fatalerror
