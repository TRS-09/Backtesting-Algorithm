from pathlib import Path
import pandas as pd
from termcolor import colored
from datetime import datetime

# Show available CSV files and return the user-selected path. ONLY FOR USE IN CONSOLE. DO NOT CALL IF USING GUI
def file_find_select():
    file_name_lst = []
    file_lst = []
    print("")
    folder = Path("/Users/teosmith/Desktop/CSV_for_Backtesting")
    for file in folder.glob("*.csv"):
        file_name_lst.append(file.name)
        file_lst.append(file)
    for i in range(0, len(file_lst)):
        file_choice_txt = colored(
            ("Option " + str(i + 1) + " = " + str(file_name_lst[i])),
            "magenta",
            attrs=["bold"],
        )
        print(file_choice_txt)
    file_choice = int(input("Enter CSV option : "))
    print("")
    return file_lst[file_choice - 1]

class ProcessCSV:
    def __init__(self, file):
        self.file = file
        #validate here
        self.opens_loc, self.closes_loc, self.date_loc, self.descendingcsv, self.lows_loc, self.highs_loc = self.validate_csv()
        self.min_year, self.max_year = self.year_range()
        self.dates = []
        self.opens = []
        self.closes = []
        self.highs = []
        self.lows = []


    # Return the minimum and maximum year available in the selected CSV.
    def year_range(self):
        max_year = 0
        min_year = 0
        with open(self.file, "r") as f:
            f.readline()
            min_year = int((((f.readline().strip("\n")).split(",")[self.date_loc]).split("-"))[0])
            for line in f:
                year = int((((line.strip("\n")).split(",")[self.date_loc]).split("-"))[0])
                if year < min_year:
                    min_year = year
                if year > max_year:
                    max_year = year
        return min_year, max_year

    # Load only the requested date window and save matching price data as instance attributes.
    def load_price_data(self, starting_year, ending_year):
        self.dates = []
        self.opens = []
        self.closes = []
        self.highs = []
        self.lows = []
        start = False

        starting_year = str(starting_year)
        ending_year = str(int(ending_year) + 1)

        with open(self.file, "r") as f:
            f.readline()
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

                    if start == True:
                        self.dates.append(line[self.date_loc])
                        self.opens.append(float(line[self.opens_loc]))
                        self.closes.append(float(line[self.closes_loc]))
                        self.highs.append(float(line[self.highs_loc]))
                        self.lows.append(float(line[self.lows_loc]))
            else:
                row = []
                for line in f:
                    split = line.split(",")
                    row.append(split)

                for line in reversed(row):
                    date = (line[self.date_loc]).split("-")
                    if len(date) == 3 and date[0] == starting_year:
                        # tells the code to begin appending the closes etc, to the variables as the selected year has passed
                        start = True
                    if len(date) == 3 and date[0] == str(int(ending_year) + 1):
                        # stops appending variables
                        start = False
                    if start == True:
                        self.dates.append((line[self.date_loc]))
                        self.opens.append(float(line[self.opens_loc]))
                        self.closes.append(float(line[self.closes_loc]))
                        self.highs.append(float(line[self.highs_loc]))
                        self.lows.append(float(line[self.lows_loc]))
        
    # Validate the csv, raising errors if invalid data is found
    # Call before doing anything else
    def validate_csv(self):
        df = pd.read_csv(self.file)
        row_count = len(df)  #length of file exluding the header row 

        # Finds out if all the headers are there, and where each header is located
        
        possbile_column_names = { #dictionary of all realistic column headers
        "0": ["date", "dates", "timestamp", "time", "datetime", "dt", "day", "date/time"],
        "1": ["open", "openprice", "open_price", "opening", "open price", "open_p"],
        "2": ["high", "highprice", "high_price", "max", "maximum", "high price", "high_p"],
        "3": ["low", "lowprice", "low_price", "min", "minimum", "low price", "low_p"],
        "4": ["close", "closeprice", "close_price", "closing", "adj close", "adjusted close", "close price", "close_p", "adj_close"]
        }

        header_locations = ["","","","",""] #date,open,high,low,close
        with open(self.file, "r") as f:
            column = 0 #counts which column its on
            f_line = (f.readline().strip("\n")).split(",") #splits the header row into a list
            for header in f_line: #iterate though headers
                for col_key in possbile_column_names: #iterate though keys
                    if header.lower() in possbile_column_names[col_key]: #if the header is in the dictionary, append the key of the current values to the list
                        header_locations[int(col_key)] = column
                column += 1

            #check all headers have been assigned a location, if not raises an error
            if "" in header_locations:
                self.fatalerror = True #ensures no other programs can be run until this value is changed to false
                print("Fatal Error: Column missing")
            else:
                self.fatalerror = False


            date_loc,opens_loc,highs_loc,lows_loc,closes_loc = header_locations[0],header_locations[1],header_locations[2],header_locations[3],header_locations[4] # assigns the variables to each data point in the list



            for ch in f.readline().strip("\n").split(",")[date_loc].strip(" "): #find out what the character splitting the day, month and year is (/,-...)
                if not ch.isdigit():
                    split_ch = ch

            #check the format of the dates (dd/mm/yyyy)
            date = f.readline().strip("\n").split(",")[date_loc].split(split_ch)
            #find a date with 1 data typer greater than 12 (must be the days if its greater than 12)
            while not(any(int(day)>13 for day in date)):
                date = f.readline().strip("\n").split(",")[date_loc].split(split_ch)

            for i in range(3):
                if len(date[i]) > 3:
                    year = i
                elif int(date[i]) >12:
                    day = i
            
            remaining = {1,2,3} - {day,year} #find the location of the day,month and year 

            month = remaining.pop()
            format_list = ["","",""]
            format_list[day] = "%d"
            format_list[month] = "%m"
            format_list[year] = "%Y"

            format = split_ch.join(format_list)     #format of the date                     
        
        
            #check every 10th line is chronological and then if its ascending and decsinding

            prev_date = datetime.strptime(f.readline().strip("\n").split(",")[date_loc],format).date() #get first date
            for i in range(0,row_count-10,10): 
                current_line = f.readline().strip("\n").split(",")[date_loc]
                current_date = datetime.strptime(current_line, format).date() #next date

                if current_date < prev_date:
                    descending_csv = True
                elif current_date > prev_date:
                    descending_csv = False
                else:
                    self.fatalerror = True
                    print("Fatal Error: Dates not comparable")
                
                prev_date = current_date


        
        return  opens_loc, closes_loc, date_loc, descending_csv, lows_loc, highs_loc

    