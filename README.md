# Smart Finance Manager: A Predictive & Goal-Oriented Tracker
#### **Student Name:** Nader Alaa Abdelwahed
#### **edX Username:** nader_364
#### **GitHub Username:** nm1542548-cmyk
#### **Video Demo:** https://youtu.be/PXVm2ELBx1c
---

The **Smart Finance Manager** is a comprehensive web application designed to help users manage their personal finances with a focus on psychological saving and predictive analysis. Unlike traditional trackers, this application acts as a financial consultant by reserving funds for goals and forecasting future spending.

---

## 🌟 Advanced Features

### 1. Goal-Based Fund Reservation (Core Logic)
This is the standout feature of the application. When a user sets a financial goal (e.g., "New Laptop"), the system monitors the total balance. Once the balance covers the goal's target, the amount is automatically moved to **"Reserved Funds."** This prevents the user from accidentally spending their savings, as the **"Available Balance"** is calculated as:
`Available = Total Income - Total Expenses - Reserved Goal Funds`.

### 2. Intelligent Notification System (Bell UI)
Implemented a professional notification system. Users receive real-time alerts for:
* **Budget Overruns:** When spending in a category exceeds the set limit.
* **Goal Completion:** When a target is met and funds are reserved.
Each notification links to a **Smart Insight Page** that analyzes the data (e.g., identifying which specific expense caused a budget leak).

### 3. Spending Forecast (AI-Lite Prediction)
The dashboard calculates a **7-day rolling average** of the user's expenses. It then projects how many days the current available balance will last. This encourages users to adjust their spending habits before they run out of money.

### 4. Data Portability (CSV Export)
Users can export their entire transaction history into a professional **CSV/Excel report** with one click, utilizing Python’s `csv` and `io` libraries for on-the-fly file generation.

### 5. Seamless Dark Mode
A modern UI/UX implementation that allows users to toggle between Light and Dark modes. Preferences are persisted across sessions using **Browser LocalStorage**.

---

## 🛠 Tech Stack

* **Backend:** Python (Flask Framework).
* **Database:** SQL (SQLite) with complex JOINs and Aggregate functions.
* **Frontend:** HTML5, CSS3 (Bootstrap 5), JavaScript (ES6+).
* **Visualization:** Chart.js for interactive expense distribution.

---

## 📂 Project Structure & File Highlights

* `app.py`: Contains the core logic, including the context processor for global notifications and the forecasting algorithms.
* `helpers.py`: Standard CS50 utility functions plus custom currency formatting.
* `static/styles.css`: Custom styling including the Dark Mode color palette and card hover animations.
* `templates/`:
    * `index.html`: The main dashboard featuring financial cards and spending charts.
    * `details.html`: The dynamic insight page for analyzing alerts.
    * `goals.html`: Interface for managing financial targets and tracking progress bars.

---

## 🚀 Design Philosophy
This project was built with the user's psychological behavior in mind. By "hiding" reserved funds from the available balance, the app enforces a disciplined saving habit. The technical challenge was maintaining data integrity across multiple SQL tables (Users, Transactions, Categories, Budgets, Goals, and Notifications) and ensuring all calculations are updated in real-time.
