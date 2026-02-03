import streamlit as st
import pandas as pd
from pandasql import sqldf
import plotly.express as px
from datetime import datetime, timedelta, date

# ------------------dashboard setup------------------
st.set_page_config(
    page_title='Community Status Dash', 
    page_icon='🕷️', 
    layout="wide", 
    initial_sidebar_state="auto", 
    menu_items=None
)
st.title("🕷️ Community Status Dash")

# ---------------parameters----------------
start_date = st.sidebar.date_input(
    'Start Date', 
    date(2024, 7, 1),
    help='Start Date of Charts'
)
end_date = st.sidebar.date_input(
    'End Date',
    date(2024, 10, 6), # Note: assume this is the current date
    help='End Date of Charts / Metrics'
)

# -----------------helpers-----------------
def show_metric(
    df: pd.DataFrame, 
    y_col: str, 
    pct_change_over_last_n_days: int,
    title: str,
    help: str = None,
    format_str='{:,}', 
    delta_color='normal'
):
    """Show metric on the dashboard with % Change vs the last n days
    Note: be sure to sort the dataframe by date before passing it to this function

    Args:
        df (pd.DataFrame): the dataframe
        y_col (str): metric col
        pct_change_over_last_n_days (int): number of days to compare the current value with
        title (str): title of the metric
        help (str): help text on the metric
        format_str (str, optional): how to format the metric. Defaults to '{:,}'.
        delta_color (str, optional): 'normal' or 'inverse'. Defaults to 'normal'.
    """
    percentage_change = (
        100 * ((df[y_col].iloc[0] / df[y_col].iloc[pct_change_over_last_n_days]) - 1)
    )
    delta='{change}% ({pct_change_over_last_n_days}d)'.format(
        change=round(percentage_change, 2),
        pct_change_over_last_n_days=pct_change_over_last_n_days
    )
    st.metric(
        title,
        value=format_str.format(df[y_col].iloc[0]),
        delta=delta,
        delta_color=delta_color,
        help=help
    )

def line_chart(df, y_col, title, date_col, hover_data=None):
    fig = px.line(
        df,
        x=date_col, 
        y=y_col, 
        title=title,
        hover_data=hover_data
    )
    st.plotly_chart(fig)

def get_all_dates_between_start_and_end(start_date, end_date):
    return pd.date_range(start_date, end_date).strftime('%Y-%m-%d')

def get_df_from_sql_query(query: str, locals: dict) -> pd.DataFrame:
    """Get a dataframe from a sql query based on the local variables in the python script

    Args:
        query (str): sql query
        locals (dict): call locals() to pass in the local variables

    Returns:
        pd.DataFrame: dataframe based on the query
    """
    return sqldf(query, locals)

# -----------------loading data-----------------
fct_accumulating_users = pd.read_csv('data.csv')
fct_accumulating_users.columns = [col.lower() for col in fct_accumulating_users.columns]

# Convert date columns to datetime for SQL compatibility
fct_accumulating_users['community_created_at'] = pd.to_datetime(fct_accumulating_users['community_created_at'], errors='coerce')
fct_accumulating_users['first_active_at'] = pd.to_datetime(fct_accumulating_users['first_active_at'], errors='coerce')
fct_accumulating_users['last_active_at'] = pd.to_datetime(fct_accumulating_users['last_active_at'], errors='coerce')

dim_dates = pd.DataFrame({'date': pd.date_range(start_date, end_date)})
dim_dates['date'] = pd.to_datetime(dim_dates['date'])

# -----------------calculate metrics-----------------
# Derive appropriate metrics based on the data using n-day rolling windows (via SQL)

with open('calculate_metrics.sql') as f:
    sql = f.read().format(start_date=start_date, end_date=end_date)

metrics_df = get_df_from_sql_query(sql, locals())
metrics_df['date'] = pd.to_datetime(metrics_df['date'])

# -----------------visualize data-----------------
# Visualize the metrics to monitor the performance of the product over time

st.header("📊 Key Metrics")

col1, col2, col3, col4 = st.columns(4)

with col1:
    show_metric(
        metrics_df,
        'communities_created',
        7,
        'Total Communities',
        'Total number of communities created',
        delta_color='normal'
    )

with col2:
    show_metric(
        metrics_df,
        'active_communities',
        7,
        'Active Communities',
        'Communities active in the last 7 days',
        delta_color='normal'
    )

with col3:
    show_metric(
        metrics_df,
        'communities_created_today',
        7,
        'New Communities (Today)',
        'Communities created today',
        delta_color='normal'
    )

with col4:
    show_metric(
        metrics_df,
        'total_messages_last_7d',
        7,
        'Messages (Last 7d)',
        'Total messages in the last 7 days',
        delta_color='normal'
    )

st.header("📈 Trends Over Time")

# Communities created over time
st.subheader("Communities Created Over Time")
line_chart(
    metrics_df.sort_values('date'),
    'communities_created',
    'Cumulative Communities Created',
    'date',
    hover_data=['communities_created_today', 'communities_created_7d_avg']
)

# Daily new communities with rolling averages
st.subheader("Daily New Communities (with Rolling Averages)")
df_plot = metrics_df.sort_values('date')[['date', 'communities_created_today', 'communities_created_7d_avg', 'communities_created_30d_avg']]
fig = px.line(
    df_plot,
    x='date',
    y=['communities_created_today', 'communities_created_7d_avg', 'communities_created_30d_avg'],
    title='Daily New Communities',
    labels={'value': 'Number of Communities', 'date': 'Date', 'variable': 'Metric'}
)
st.plotly_chart(fig)

# Active communities over time
st.subheader("Active Communities Over Time")
line_chart(
    metrics_df.sort_values('date'),
    'active_communities',
    'Active Communities (Last 7 Days)',
    'date'
)

# Communities activated vs created
st.subheader("Community Activation Rate")
line_chart(
    metrics_df.sort_values('date'),
    'communities_activated_today',
    'Daily Communities Activated',
    'date',
    hover_data=['communities_created_today', 'activation_rate']
)

# Messages over time
st.subheader("Messages Activity")
line_chart(
    metrics_df.sort_values('date'),
    'total_messages_last_7d',
    'Total Messages (Last 7 Days)',
    'date',
    hover_data=['messages_7d_avg']
)

# -----------------discussion (last 15 minutes)----------------
st.header("💭 Analysis & Discussion")

st.subheader("1. What else should be added? How to approach doing so?")

st.markdown("""
**Additional Metrics to Consider:**
- **Retention Metrics**: 
  - Day 1, Day 7, Day 30 retention rates
  - Churn rate (communities that stopped being active)
- **Engagement Metrics**:
  - Average messages per active community
  - Distribution of message counts (identify power users)
  - Time to first activity (from creation to first_active_at)
- **Cohort Analysis**:
  - Track communities by creation cohort
  - Compare activation rates across different time periods
- **Segmentation**:
  - Communities by activity level (high/medium/low)
  - Geographic or demographic breakdowns if available

**Approach:**
1. Start with business questions: What decisions need to be made?
2. Identify leading vs lagging indicators
3. Create hypotheses about what drives success
4. Build metrics to test those hypotheses
5. Iterate based on stakeholder feedback
""")

st.subheader("2. How is this product performing? How to gauge this?")

# Calculate some performance indicators
latest_date = metrics_df['date'].max()
latest_metrics = metrics_df[metrics_df['date'] == latest_date].iloc[0]

st.markdown(f"""
**Current Performance Indicators:**

- **Growth**: {latest_metrics['communities_created']:,} total communities created
- **Activation**: {latest_metrics['active_communities']:,} active communities ({latest_metrics['active_communities']/latest_metrics['communities_created']*100:.1f}% of total)
- **Recent Growth**: {latest_metrics['communities_created_7d_avg']:.1f} avg communities/day (7-day)
- **Engagement**: {latest_metrics['total_messages_last_7d']:,.0f} messages in last 7 days

**Key Metrics to Monitor:**
1. **Growth Rate**: Is the number of new communities increasing or decreasing?
2. **Activation Rate**: What % of created communities become active?
3. **Retention**: Are communities staying active over time?
4. **Engagement**: Are active communities generating messages?
5. **Health Score**: Combination of growth, activation, and engagement

**Gauging Performance:**
- Compare current metrics to historical averages
- Set targets based on business goals
- Monitor trends (not just point-in-time values)
- Use cohort analysis to understand lifecycle
""")

st.subheader("3. How to figure out how to improve performance?")

st.markdown("""
**Analytical Approach:**

1. **Identify Bottlenecks**:
   - Where in the funnel are we losing communities?
   - What's the drop-off from created → activated → engaged?

2. **Correlation Analysis**:
   - What features/characteristics correlate with high engagement?
   - Compare communities with high vs low message counts
   - Analyze time-to-activation patterns

3. **A/B Testing Framework**:
   - Test onboarding improvements
   - Experiment with engagement features
   - Measure impact on activation and retention

4. **Segmentation Analysis**:
   - Identify high-value community types
   - Focus improvement efforts on segments with highest potential

5. **Predictive Modeling**:
   - Build models to predict which communities will become active
   - Identify early warning signs of churn
   - Prioritize interventions

**Actionable Steps:**
- Set up automated alerts for metric anomalies
- Create weekly/monthly performance reports
- Establish feedback loops with product and engineering teams
- Track feature launches and their impact on metrics
""")