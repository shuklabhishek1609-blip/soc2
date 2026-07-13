# SOC2 Report Analyzer
### Overview and Setup Guide

---

## What Is This?

The SOC2 Analyzer is a web application that uses Artificial Intelligence to automatically read and analyze SOC2 compliance reports. Instead of manually reading through a 50 to 200 page PDF report, you simply upload it and the AI extracts everything important within minutes.

The results are displayed in a clean dashboard and can be exported to a professional Excel spreadsheet with one click.

---

## What It Does

You upload a SOC2 PDF report through the web browser. The AI reads every page of the document and extracts all the important compliance data automatically. Results appear in an organized dashboard on screen. You then download a fully formatted Excel file with everything neatly organized inside.

---

## What Gets Extracted

The application pulls out the organization name and auditor firm, the report type (Type I or Type II), the audit period including start and end dates, and the auditor opinion such as Unqualified or Qualified. It also extracts every control that was tested — typically between 50 and 200 controls — along with the pass, fail, or exception status for each one. All exceptions and deviations are captured with severity ratings. Complementary User Entity Controls, subservice organizations, risk areas, and an executive findings summary are also included.

---

## What You Get in the Excel Export

The downloaded Excel file contains six professionally formatted sheets. The first sheet is an Executive Summary with organization details, the auditor opinion, the audit period, and key findings. The second sheet is a Controls Matrix listing every control tested with color coded results — exception rows are highlighted in red. The third sheet is an Exceptions Log with all exceptions sorted and color coded by severity. The fourth sheet covers CUECs. The fifth covers subservice organizations referenced in the report. The sixth is a Risk Summary with all identified risk areas and their severity ratings.

---

## Your Data Stays With You

This application runs entirely on your own computer. No data is sent to any third party server. The only external service used is the Anthropic AI API, which receives the report content to perform the analysis — similar to how you would paste text into ChatGPT, except it is done automatically through code. You are in full control of your data at all times.

---

## What You Need to Run It

Before running the application for the first time, three things need to be installed on your computer. First, Python version 3.11 or newer, available at python.org. Second, Node.js LTS version, available at nodejs.org. Third, an Anthropic API Key which you obtain by signing up at console.anthropic.com and adding credits to your account.

---

## First Time Setup

Step 1 is to add your API key. Open the file located at soc2-analyzer\backend\.env using Notepad. Find the line that says ANTHROPIC_API_KEY= and replace the placeholder text with your actual Anthropic API key. Save the file.

Step 2 is to start the backend. Open a terminal window, navigate to the backend folder, and run the following two commands one at a time. The first command is "python -m pip install -r requirements.txt" which installs all required packages. The second command is "python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000" which starts the server. Wait until you see the message "Application startup complete."

Step 3 is to start the frontend. Open a second terminal window, navigate to the frontend folder, and run "npm install" followed by "npm run dev". Wait until you see "Local: http://localhost:5173".

Step 4 is to open your web browser and go to http://localhost:5173. Create an account, log in, and you are ready to use the application.

---

## Every Time After the First Setup

The installation only needs to be done once. After that, starting the app each time only requires running the server command in one terminal window and the frontend command in a second terminal window, then opening the browser to http://localhost:5173.

---

## Project Files and What They Do

The project is divided into two main folders — the backend and the frontend.

The backend folder contains the server side of the application written in Python. Inside it, the main.py file is the entry point that starts the web server. The config.py file loads all settings from the .env file including your API key. The database.py file manages the connection to the local database. The dependencies.py file handles shared authentication logic used across the application.

Inside the models folder, user.py defines the database table for user accounts, report.py defines the table for uploaded reports, and analysis.py defines the table where all AI extracted results are stored.

Inside the schemas folder, the files define the exact shape and validation rules for data coming in and going out of the API.

Inside the routers folder, auth.py handles the register, login, and token endpoints. reports.py handles uploading, listing, and deleting reports. analysis.py handles checking analysis progress and retrieving results. export.py handles generating and downloading the Excel and CSV files.

Inside the services folder, auth_service.py handles password hashing and token creation. pdf_service.py handles reading PDF files and extracting text or images from each page. ai_service.py sends the extracted content to Claude AI and parses the response. analysis_service.py runs the full pipeline from start to finish as a background process. export_service.py builds the formatted Excel workbook with all six sheets.

Inside the utils folder, prompts.py contains the exact instructions sent to the AI telling it what to extract and in what format. exceptions.py defines custom error types used throughout the application.

The uploads folder is where uploaded PDF files are stored on your machine. The exports folder is where generated Excel files are temporarily stored. The soc2_analyzer.db file is the database that gets created automatically on first run. The requirements.txt file lists all Python packages that need to be installed. The .env file holds your private settings and API key.

The frontend folder contains the browser side of the application written in React and TypeScript. The main.tsx file is the entry point that starts the React application. App.tsx handles page routing and protects pages that require login.

Inside the api folder, client.ts sets up the HTTP client with automatic token refresh. auth.ts contains the login and register functions. reports.ts contains the upload and listing functions. analysis.ts contains the status polling and result fetching functions. export.ts contains the Excel and CSV download functions.

Inside the pages folder, LoginPage.tsx is the sign in screen. RegisterPage.tsx is the create account screen. DashboardPage.tsx is the report history list. UploadPage.tsx is the drag and drop upload screen. ReportDetailPage.tsx is the full analysis results screen with tabbed sections.

The authStore.ts file stores the logged in user information and keeps the session active across page refreshes. The types folder contains TypeScript definitions that keep the code accurate and error free.

---

## How the AI Works

The application uses Claude, an AI model made by Anthropic. When a report is uploaded the PDF is opened and all text is extracted page by page. If the PDF is a scanned image with no readable text, each page is converted to an image and the AI reads the images directly. The extracted content is then sent to Claude with specific instructions asking it to find and return structured compliance data in a precise format. Claude returns the results and they are saved to the local database and displayed in the dashboard.

The AI is given precise instructions including the exact data format expected. It is instructed to return a blank value for any field it cannot find rather than guessing, which ensures the results are accurate and trustworthy.

---

All data remains on your local machine. The application requires an active internet connection only to communicate with the Anthropic AI API during the analysis process.
