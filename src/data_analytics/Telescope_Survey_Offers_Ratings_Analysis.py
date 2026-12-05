# # 📡 Telescope Project: Telecom Survey & Offers Analysis
# *A descriptive analysis of customer ratings, customer preferences and market offers for four telecom providers: **Vodafone, Orange, WE and Etisalat**.*
# 
# | Part | Focus | Content |
# |:---:|---|---|
# | **0** | ⚙️ Setup | Libraries, data loading, shared settings |
# | **A** | 📋 Survey | Responses, ratings and preferences (statistics → charts → comparisons) |
# | **B** | 🏷️ Offers | Prices, quotas, speeds and validity (statistics → charts → comparisons) |
# 
# ---
# ## ⚙️ Part 0: Setup
# ### 0.1 Install Libraries
# Installs every package used in this notebook inside the Colab runtime.
# > 💡 Run it once per session. If you work locally and the libraries are already installed, you can skip it.


# In[2]:


# Install required libraries
# !pip install pandas numpy matplotlib seaborn plotly scipy missingno


# ### 0.2 Import Libraries & Global Settings
# Loads the toolkit used throughout the notebook:
# 
# | Library | Role |
# |---|---|
# | `pandas`, `numpy` | Data handling and calculations |
# | `matplotlib`, `seaborn` | Static charts |
# | `plotly.express` | Interactive charts (hover to see details) |
# | `missingno` | Missing-values visualisation |
# | `scipy.stats` | Statistical functions |
# 
# It also applies a clean `whitegrid` chart theme, shows all columns, limits output to 100 rows, formats numbers to 2 decimals and silences warnings for a cleaner output.


# In[4]:


import pandas as pd
import numpy as np

import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px

import missingno as msno

from scipy import stats

import warnings
warnings.filterwarnings('ignore')

# Visualization settings
sns.set_theme(style="whitegrid")
plt.rcParams['figure.figsize'] = (10, 6)

pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', 100)
pd.set_option('display.float_format', '{:.2f}'.format)

print("Libraries imported successfully!")


# ### 0.3 Load the Raw Datasets
# Reads the four CSV files into DataFrames:
# 
# - 🏷️ `offers`: telecom offers collected from provider websites
# - ⭐ `ratings`: survey ratings (1–5) per category
# - 📊 `preferences`: importance ranking of the factors
# - 👤 `responses`: respondent profile (company, tenure, spending, comment)
# 
# > 💡 The files must be in the Colab working directory (upload them from the **Files** panel on the left).


# In[6]:


offers = pd.read_csv('cleaned_telecom_offers.csv')

preferences = pd.read_csv('survey_preferences.csv')

ratings = pd.read_csv('survey_ratings.csv')

responses = pd.read_csv('survey_responses.csv')

print("All datasets loaded successfully!")


# ### 0.4 Short Aliases & Shape Check
# Reloads the files under short names (`resp`, `rate`, `pref`, `offers`) used in the rest of the notebook, and prints the shape of each one as a sanity check.
# 
# > ✅ **Expected:** 129 respondents, 774 ratings (6 per respondent), 645 preferences (5 per respondent) and 306 offers. Any other number means a wrong or incomplete file.


# In[8]:

resp = pd.read_csv('survey_responses.csv')
rate = pd.read_csv('survey_ratings.csv')
pref = pd.read_csv('survey_preferences.csv')
offers = pd.read_csv('cleaned_telecom_offers.csv')

print(resp.shape, rate.shape, pref.shape, offers.shape)


# ### 0.5 Shared Orders & Colour Palettes (Survey)
# Defines the fixed category orders and the brand colours of each company, so **every table and chart shows the same order and colours**: Vodafone 🔴, Orange 🟠, WE 🟣, Etisalat 🟢.
# 
# Ordered categories (tenure, spending, ratings, preferences) are listed explicitly because alphabetical order would be misleading.


# In[10]:

# Fixed orders and colors, used in all charts
company_order = ['Vodafone', 'Orange', 'WE', 'Etisalat']
company_colors = {'Vodafone': '#E60000', 'Orange': '#FF7900', 'WE': '#5B2C83', 'Etisalat': '#2E9E4F'}

tenure_order = ['Less than 6 months', '6 months to 2 years', 'More than 2 years']
spend_order = ['Less than 100 EGP', '100 to less than 250 EGP', '250 to less than 500 EGP',
               '500 to less than 800 EGP', 'More than 800 EGP']
rating_order = ['Network Quality', 'Internet Quality', 'Price', 'Customer Service',
                'Mobile Application', 'Overall Satisfaction']
pref_order = ['Network', 'Price', 'Offers', 'Application', 'Customer Service']


# ### 0.6 Build Analysis Tables
# The three survey files are linked by `survey_response_id`. This cell prepares two views:
# 
# 1. **Long tables** (`rate_m`, `pref_m`): ratings and preferences with company, tenure and spending attached, for group comparisons.
# 2. **Wide table** (`wide`): one row per respondent with the six ratings as columns, for correlations and boxplots.
# 
# > 💡 Keep the files separate for counting, and use these merged tables only when you compare groups. Merging everything into one table would duplicate rows.


# In[12]:

# Add company / tenure / spending to the ratings and preferences tables
dims = resp[['survey_response_id', 'company_name', 'tenure_category', 'spending_category']]
rate_m = rate.merge(dims, on='survey_response_id')
pref_m = pref.merge(dims, on='survey_response_id')

# Wide table: one row per respondent
rate_w = rate.pivot(index='survey_response_id', columns='rating_category', values='rating_score')[rating_order]
wide = dims.set_index('survey_response_id').join(rate_w)

wide.head()


# ---
# # 📋 Part A: Survey Analysis
# ## A1. Statistics
# ### A1.1 Preview of Responses
# First rows of `survey_responses`: one row per respondent with company, tenure, spending category and the free-text comment.


# In[14]:

resp.head()


# ### A1.2 Structure & Data Types
# Column names, data types and non-null counts.
# > 💡 **Look for:** columns with fewer non-null values than the total rows, and columns whose data type is not what you expect.


# In[16]:

resp.info()


# ### A1.3 Survey Overview
# Key numbers at a glance: number of respondents, collection period, and the number of ratings and preference rows per respondent.


# In[18]:

print('Respondents      :', resp['survey_response_id'].nunique())
print('Date range       :', resp['submission_date'].min(), '->', resp['submission_date'].max())
print('Ratings per resp :', len(rate) // len(resp))
print('Prefs per resp   :', len(pref) // len(resp))


# ### A1.4 Missing Values
# Count of missing values in each column of the responses file.
# > 💡 Only the comment column is expected to have gaps (a respondent may skip it).


# In[20]:

resp.isna().sum()


# ### A1.5 Respondent Profile: Company
# Number and share of respondents for each provider.
# > ⚠️ **Sample-size warning:** a provider with very few respondents (Etisalat) gives unstable averages, so treat its results as indicative only.


# In[22]:

# Company
c = resp['company_name'].value_counts().reindex(company_order)
pd.DataFrame({'n': c, 'pct': (c / c.sum() * 100).round(1)})


# ### A1.6 Respondent Profile: Tenure
# How long respondents have been with their provider.
# > 💡 A heavily skewed distribution means this variable cannot support reliable group comparisons.


# In[24]:

# Tenure
t = resp['tenure_category'].value_counts().reindex(tenure_order)
pd.DataFrame({'n': t, 'pct': (t / t.sum() * 100).round(1)})


# ### A1.7 Respondent Profile: Monthly Spending
# Distribution of respondents across the monthly spending bands (ordered from lowest to highest).


# In[26]:

# Spending
s = resp['spending_category'].value_counts().reindex(spend_order)
pd.DataFrame({'n': s, 'pct': (s / s.sum() * 100).round(1)})


# ### A1.8 NLP Eligibility
# Share of comments flagged `is_nlp_eligible`, meaning they are usable for text analysis later.


# In[28]:

# NLP eligibility
n = resp['is_nlp_eligible'].value_counts()
pd.DataFrame({'n': n, 'pct': (n / n.sum() * 100).round(1)})


# ### A1.9 Comment Length
# Creates `comment_words` (number of words per comment) and summarises it with `describe()`.
# > 💡 **Look for:** the gap between mean and median. A mean far above the median means a few very long comments pull the average up.


# In[30]:

resp['comment_words'] = resp['comment_original'].fillna('').str.split().str.len()
resp['comment_words'].describe().round(1)


# ### A1.10 NLP Eligibility by Company
# Cross-tabulation of eligible and non-eligible comments for each provider, to check whether any company has less usable text than the others.


# In[32]:

# NLP eligibility by company
pd.crosstab(resp['company_name'], resp['is_nlp_eligible']).reindex(company_order)


# ### A1.11 Rating Summary Statistics
# For every rating category: count, mean, median, standard deviation, min and max, sorted from the **highest to the lowest mean**.
# > 💡 **Look for:** the lowest-scoring categories (the pain points) and a high standard deviation, which means opinions are divided.


# In[34]:

rating_stats = rate.groupby('rating_category')['rating_score'].agg(['count', 'mean', 'median', 'std', 'min', 'max'])
rating_stats = rating_stats.round(2).sort_values('mean', ascending=False)
rating_stats


# ### A1.12 Rating Score Distribution (%)
# Percentage of 1, 2, 3, 4 and 5 scores inside each rating category.
# > 💡 Two categories can share the same average but have very different shapes. This table shows whether answers are concentrated or polarised.


# In[36]:

# Distribution of scores (%) per category
dist = pd.crosstab(rate['rating_category'], rate['rating_score'], normalize='index').reindex(rating_order) * 100
dist.round(1)


# ### A1.13 Negative vs Positive Share
# - **Negative** = scores 1–2
# - **Positive** = scores 4–5
# 
# A simple and easy-to-communicate view of satisfaction for each category.


# In[38]:

# % negative (1-2) vs % positive (4-5)
neg = (rate['rating_score'] <= 2).groupby(rate['rating_category']).mean() * 100
pos = (rate['rating_score'] >= 4).groupby(rate['rating_category']).mean() * 100
pd.DataFrame({'negative_%': neg, 'positive_%': pos}).reindex(rating_order).round(1)


# ### A1.14 Importance Ranking: Summary Statistics
# Mean, median and standard deviation of the importance rank for each factor (**1 = most important**), plus how many respondents ranked it #1 and the percentage.
# > 💡 **Lower mean rank = more important.**


# In[40]:

pref_stats = pref.groupby('preference_factor')['importance_rank'].agg(['mean', 'median', 'std']).round(2)
pref_stats['rank1_count'] = (pref['importance_rank'] == 1).groupby(pref['preference_factor']).sum()
pref_stats['rank1_pct'] = (pref_stats['rank1_count'] / len(resp) * 100).round(1)
pref_stats = pref_stats.sort_values('mean')
pref_stats


# ### A1.15 Rank Distribution
# How many times each factor received each rank (1–5).
# > 💡 Shows whether a factor is clearly a top priority or whether opinions are spread across all ranks.


# In[42]:

# Rank distribution (count)
pd.crosstab(pref['preference_factor'], pref['importance_rank']).reindex(pref_order)


# ### A1.16 Data Quality Check: Ranking Consistency
# Each respondent should give **5 different ranks (1 to 5)**. This check counts the respondents who repeated a rank.
# > ⚠️ **Important caveat:** if the total number of Rank-1 picks is higher than the number of respondents, then some respondents gave Rank 1 to more than one factor. Mention this limitation when you report the preference results.


# In[44]:

# Data quality: each respondent should have 5 different ranks (1..5)
unique_ranks = pref.groupby('survey_response_id')['importance_rank'].nunique()
print('Respondents with repeated ranks:', (unique_ranks < 5).sum(), 'of', len(unique_ranks))
print('Total Rank-1 picks             :', (pref['importance_rank'] == 1).sum(), '(more than', len(resp), 'respondents)')


# ### A1.17 Average Rating by Company
# Mean rating of every category for each provider.
# > 💡 **Look for:** a provider that is consistently low or high across all categories, and categories where providers differ the most.


# In[46]:

by_company = rate_m.pivot_table(index='rating_category', columns='company_name',
                                values='rating_score', aggfunc='mean')
by_company = by_company.reindex(index=rating_order, columns=company_order).round(2)
by_company


# ### A1.18 Average Rating by Spending Level
# Whether higher-spending customers are more or less satisfied.
# > ⚠️ The highest spending band has very few respondents, so its averages are less reliable.


# In[48]:

by_spend = rate_m.pivot_table(index='rating_category', columns='spending_category',
                              values='rating_score', aggfunc='mean')
by_spend = by_spend.reindex(index=rating_order, columns=spend_order).round(2)
by_spend


# ### A1.19 Importance by Company: Mean Rank
# How each company's customers rank the five factors on average (**lower = more important**).


# In[50]:

# Mean rank (lower = more important)
pref_company = pref_m.pivot_table(index='preference_factor', columns='company_name',
                                  values='importance_rank', aggfunc='mean')
pref_company = pref_company.reindex(index=pref_order, columns=company_order).round(2)
pref_company


# ### A1.20 Importance by Company: Share Ranking #1
# The percentage of each company's respondents who ranked a factor as their **top priority**.


# In[52]:

# % who ranked the factor #1
rank1_company = (pref_m['importance_rank'] == 1).groupby([pref_m['preference_factor'], pref_m['company_name']]).mean().unstack() * 100
rank1_company = rank1_company.reindex(index=pref_order, columns=company_order).round(1)
rank1_company


# ### A1.21 Importance vs Satisfaction Table
# Combines both survey sections in one table:
# 
# - **Importance** = `6 − mean rank` (higher = more important)
# - **Satisfaction** = mean rating of the matching category
# 
# > 💡 *Offers* is left out because it has no matching rating category. A factor with **high importance and low satisfaction** is a priority to improve.


# In[54]:

# Offers has no rating category, so it is left out here
factor_to_rating = {'Network': 'Network Quality', 'Price': 'Price',
                    'Customer Service': 'Customer Service', 'Application': 'Mobile Application'}

gap = pd.DataFrame({'importance': 6 - pref.groupby('preference_factor')['importance_rank'].mean()})
gap['satisfaction'] = gap.index.map(lambda f: rate.loc[rate['rating_category'] == factor_to_rating.get(f), 'rating_score'].mean())
gap = gap.dropna().round(2).sort_values('importance', ascending=False)
gap


# ---
# ## A2. Charts
# ### A2.1 Missing Values
# Bar chart of the completeness of every column in the responses file. Full bars mean complete data.


# In[56]:

######charts
# missing values

msno.bar(resp, figsize=(10, 4))
plt.title('Missing values - survey_responses')
plt.show()


# ### A2.2 Respondents by Company
# Number of respondents per provider.
# > 💡 Unequal bars mean unequal sample sizes, so keep that in mind when comparing companies later.


# In[58]:

# respondent by company

plt.figure(figsize=(7, 4))
ax = sns.countplot(data=resp, x='company_name', order=company_order, palette=company_colors)
ax.bar_label(ax.containers[0])
plt.title('Respondents by Company')
plt.xlabel('')
plt.show()


# ### A2.3 Tenure
# Distribution of respondents by how long they have used their provider.


# In[60]:

# tenure
plt.figure(figsize=(7, 4))
ax = sns.countplot(data=resp, x='tenure_category', order=tenure_order, color='#4C72B0')
ax.bar_label(ax.containers[0])
plt.title('Tenure')
plt.xlabel('')
plt.show()


# ### A2.4 Monthly Spending
# Distribution of respondents across spending bands.


# In[62]:

# monthly spending
plt.figure(figsize=(9, 4))
ax = sns.countplot(data=resp, x='spending_category', order=spend_order, color='#55A868')
ax.bar_label(ax.containers[0])
plt.title('Monthly Spending')
plt.xlabel('')
plt.xticks(rotation=20)
plt.show()


# ### A2.5 Comment Length
# Histogram of comment length in words (capped at 80 to keep the chart readable). The dashed line marks the **median**.


# In[64]:

# comment length

plt.figure(figsize=(8, 4))
sns.histplot(resp['comment_words'].clip(upper=80), bins=20, color='#8172B2')
plt.axvline(resp['comment_words'].median(), color='black', linestyle='--', label='median')
plt.title('Comment Length (words, capped at 80)')
plt.xlabel('Words')
plt.legend()
plt.show()


# ### A2.6 NLP-Eligible Comments by Company
# Eligible vs non-eligible comments for each provider.


# In[66]:

# nlp elidible comment by company
plt.figure(figsize=(7, 4))
sns.countplot(data=resp, x='company_name', hue='is_nlp_eligible', order=company_order)
plt.title('NLP-Eligible Comments by Company')
plt.xlabel('')
plt.show()


# ### A2.7 Average Rating by Category
# Horizontal bars of the mean rating, sorted from highest to lowest. The dashed line at **3** marks the neutral midpoint.
# > 💡 Bars that stop **left of the line** are categories where customers are, on average, unsatisfied.


# In[68]:

# average rating by category

plt.figure(figsize=(8, 4))
order = rating_stats.index
ax = sns.barplot(data=rate, x='rating_score', y='rating_category', order=order, errorbar=None, color='#4C72B0')
ax.bar_label(ax.containers[0], fmt='%.2f')
plt.axvline(3, color='grey', linestyle='--')
plt.title('Average Rating by Category (1-5)')
plt.xlabel('Mean rating')
plt.ylabel('')
plt.show()


# ### A2.8 Rating Distribution (%) 🖱️ *Interactive*
# Stacked bars showing how scores 1–5 are split inside each category (red = low, green = high). Hover over a segment for the exact percentage.
# > 💡 A large red share signals a pain point. A large green share signals a strength.


# In[70]:

# rating distribution(%)

d = dist.reset_index().melt(id_vars='rating_category', var_name='score', value_name='pct')
d['score'] = d['score'].astype(str)

fig = px.bar(d, y='rating_category', x='pct', color='score', orientation='h',
             category_orders={'rating_category': rating_order[::-1]},
             color_discrete_sequence=['#C44E52', '#DD8452', '#CCCCCC', '#8CC084', '#2E8B57'],
             title='Rating Distribution (%)')
fig.show()


# ### A2.9 Importance: Mean Rank
# Average importance rank for each factor. **The shorter the bar, the more important the factor** (1 = most important).


# In[72]:

# preferece mean rank

plt.figure(figsize=(8, 4))
order = pref_stats.index
ax = sns.barplot(data=pref, x='importance_rank', y='preference_factor', order=order, errorbar=None, color='#DD8452')
ax.bar_label(ax.containers[0], fmt='%.2f')
plt.title('Mean Importance Rank (lower = more important)')
plt.xlabel('Mean rank')
plt.ylabel('')
plt.show()


# ### A2.10 Importance: Share Ranking #1
# Percentage of respondents who put each factor in first place. This shows the clearest top priorities.


# In[74]:

#preference: % ranking factor #1

plt.figure(figsize=(8, 4))
data = pref_stats['rank1_pct'].sort_values(ascending=False)
ax = sns.barplot(x=data.values, y=data.index, color='#4C72B0')
ax.bar_label(ax.containers[0], fmt='%.1f%%')
plt.title('% of Respondents Ranking the Factor #1')
plt.xlabel('%')
plt.show()


# ### A2.11 Rank Distribution Heatmap
# Number of times each factor received each rank. Darker cells mean more respondents.
# > 💡 A dark cell at Rank 1 means the factor is a clear top priority.


# In[76]:

# preference: rank distribution

plt.figure(figsize=(7, 4))
sns.heatmap(pd.crosstab(pref['preference_factor'], pref['importance_rank']).reindex(pref_order),
            annot=True, fmt='d', cmap='Blues')
plt.title('Rank Distribution (count)')
plt.xlabel('Rank given')
plt.ylabel('')
plt.show()


# ---
# ## A3. Comparisons
# ### A3.1 Ratings by Company: Bar Chart
# Side-by-side average ratings of the four providers in every category. The dashed line marks the neutral score of 3.


# In[78]:

# comparisons
# ratings by company (bars)

plt.figure(figsize=(12, 5))
sns.barplot(data=rate_m, x='rating_category', y='rating_score', hue='company_name',
            order=rating_order, hue_order=company_order, palette=company_colors, errorbar=None)
plt.axhline(3, color='grey', linestyle='--')
plt.title('Average Rating by Company and Category')
plt.xlabel('')
plt.ylabel('Mean rating')
plt.xticks(rotation=15)
plt.legend(title='')
plt.show()


# ### A3.2 Ratings by Company: Heatmap
# The same comparison as a colour map (red = low, green = high), where strengths and weaknesses are easy to spot.


# In[80]:

# ratings by company
plt.figure(figsize=(7, 5))
sns.heatmap(by_company, annot=True, fmt='.2f', cmap='RdYlGn', vmin=1.5, vmax=4)
plt.title('Mean Rating: Category x Company')
plt.xlabel('')
plt.ylabel('')
plt.show()


# ### A3.3 Overall Satisfaction by Company
# Boxplot with individual responses (dots) of the overall satisfaction score for each provider. It shows the median, the spread and any outliers.


# In[82]:

# overall satisfaction by company

plt.figure(figsize=(8, 5))
sns.boxplot(data=wide, x='company_name', y='Overall Satisfaction', order=company_order, palette=company_colors)
sns.stripplot(data=wide, x='company_name', y='Overall Satisfaction', order=company_order, color='black', alpha=0.3, size=3)
plt.title('Overall Satisfaction by Company')
plt.xlabel('')
plt.show()


# ### A3.4 Overall Satisfaction Distribution by Company (%) 🖱️ *Interactive*
# Share of each score (1–5) within each provider. It shows whether low satisfaction comes from many low scores or from fewer high ones.


# In[84]:

# overall satisfaction distribution by company (%)

d = (pd.crosstab(wide['company_name'], wide['Overall Satisfaction'], normalize='index') * 100).reindex(company_order)
d = d.reset_index().melt(id_vars='company_name', var_name='score', value_name='pct')
d['score'] = d['score'].astype(str)

fig = px.bar(d, y='company_name', x='pct', color='score', orientation='h',
             category_orders={'company_name': company_order[::-1]},
             color_discrete_sequence=['#C44E52', '#DD8452', '#CCCCCC', '#8CC084', '#2E8B57'],
             title='Overall Satisfaction Distribution by Company (%)')
fig.show()


# ### A3.5 Ratings by Spending Level
# Heatmap of average ratings across spending bands.
# > ⚠️ The highest spending group is very small, so do not draw strong conclusions from it.


# In[86]:

# ratings by spending level

plt.figure(figsize=(9, 5))
sns.heatmap(by_spend, annot=True, fmt='.2f', cmap='RdYlGn', vmin=1.5, vmax=4)
plt.title('Mean Rating by Spending Level (the ">800" group is very small)')
plt.xlabel('')
plt.ylabel('')
plt.xticks(rotation=20)
plt.show()


# ### A3.6 Importance by Company: Mean Rank
# Do customers of different providers value different things? **Lower number = more important.**


# In[88]:

# preferences by company: mean rank

plt.figure(figsize=(7, 4))
sns.heatmap(pref_company, annot=True, fmt='.2f', cmap='Blues_r')
plt.title('Mean Rank by Company (lower = more important)')
plt.xlabel('')
plt.ylabel('')
plt.show()


# ### A3.7 Importance by Company: Share Ranking #1
# Percentage of each company's customers who ranked each factor as their top priority.


# In[90]:

# Preferences by company: % ranking #1

plt.figure(figsize=(7, 4))
sns.heatmap(rank1_company, annot=True, fmt='.0f', cmap='Blues')
plt.title('% Ranking the Factor #1, by Company')
plt.xlabel('')
plt.ylabel('')
plt.show()


# ### A3.8 Importance vs Satisfaction: Priority Matrix 🖱️ *Interactive*
# Each point is a factor. The dashed lines mark the average importance and the average satisfaction.
# 
# | Position | Meaning |
# |---|---|
# | ⬇️➡️ **Bottom-right** | Important but unsatisfying → **priority to fix** |
# | ⬆️➡️ Top-right | Important and satisfying → keep it up |
# | ⬇️⬅️ Bottom-left | Less important and low satisfaction → monitor |
# | ⬆️⬅️ Top-left | Less important but high satisfaction → no urgent action |


# In[92]:

# importance vs satisfaction
g = gap.reset_index()

fig = px.scatter(g, x='importance', y='satisfaction', text='preference_factor', size_max=15,
                 title='Importance vs Satisfaction')
fig.update_traces(textposition='top center', marker=dict(size=14))
fig.add_vline(x=g['importance'].mean(), line_dash='dash', line_color='grey')
fig.add_hline(y=g['satisfaction'].mean(), line_dash='dash', line_color='grey')
fig.update_xaxes(title='Importance (6 - mean rank)')
fig.update_yaxes(title='Satisfaction (mean rating)')
fig.show()
# Bottom-right = important but low satisfaction = priority to fix


# ### A3.9 Correlation Between Ratings
# How strongly the six ratings move together (from −1 to +1).
# > 💡 The row of **Overall Satisfaction** shows which categories are most connected to general satisfaction, so they are the likely drivers.


# In[94]:

# correlation between ratings

corr = wide[rating_order].corr().round(2)

plt.figure(figsize=(7, 5))
sns.heatmap(corr, annot=True, cmap='coolwarm', vmin=-1, vmax=1)
plt.title('Correlation Between Ratings')
plt.show()


# ---
# # 🏷️ Part B: Telecom Offers Analysis
# ## B0. Setup
# ### B0.1 Shared Orders & Colour Palettes (Offers)
# Fixed orders and colours for the offers analysis (same brand colours as the survey), plus the ordered list of offer-validity groups.
# 
# The **four offer categories** come from the data: Fixed Home, Home Wireless, Mobile Data and Mobile Plans.


# In[96]:

### Shared settings

provider_order = ['Vodafone', 'Orange', 'WE', 'Etisalat']
provider_colors = {'Vodafone': '#E60000', 'Orange': '#FF7900', 'WE': '#5B2C83', 'Etisalat': '#2E9E4F'}

category_order = ['Fixed Home', 'Home Wireless', 'Mobile Data', 'Mobile Plans']
validity_order = ['1 day or less', '2-7 days', '8-14 days', '15-31 days', '32-90 days', 'Annual (365)']


# ### B0.2 Preview of Raw Offers
# Displays the offers dataset as loaded: provider, title, type, price, quota, speed, validity, description and category.


# In[98]:

offers


# ### B0.3 Feature Engineering
# The raw columns are not directly comparable (quotas in MB, GB and TB, prices for 1 day, 30 days or a year), so we add helper columns:
# 
# | New column | Meaning |
# |---|---|
# | `quota_gb` | Data quota converted to GB (only for GB, MB and TB units) |
# | `monthly_price` | Price converted to 30 days (only for offers valid 28+ days; annual offers are divided by 365 × 30) |
# | `price_per_gb` | Price ÷ quota in GB (free offers excluded) |
# | `is_free` | `True` when the price is 0 |
# | `validity_group` | Validity period grouped into readable bands |
# | `target_group` | `home`, `mobile` or `specific segment` |
# 
# The provider name `We` is also renamed to `WE` to match the survey file.


# In[100]:

df = offers.copy()

# Same naming as the survey file
df['provider_name'] = df['provider_name'].replace({'We': 'WE'})

# Data quota in GB (minutes, units, KIX ... stay empty)
to_gb = {'GB': 1, 'MB': 1 / 1024, 'TB': 1024}
df['quota_gb'] = df['quota_amount'] * df['quota_unit'].map(to_gb)

# Monthly price (annual offers are divided by 365 and multiplied by 30)
df['monthly_price'] = np.where(df['validity_days'] >= 28, df['price_egp'] / df['validity_days'] * 30, np.nan)

# Price per GB (free offers excluded)
df['price_per_gb'] = np.where((df['quota_gb'] > 0) & (df['price_egp'] > 0), df['price_egp'] / df['quota_gb'], np.nan)

df['is_free'] = df['price_egp'] == 0

df['validity_group'] = pd.cut(df['validity_days'], bins=[0, 1, 7, 14, 31, 100, 366], labels=validity_order)

df['target_group'] = np.where(df['target_customer'].isin(['home', 'mobile']), df['target_customer'], 'specific segment')

df[['provider_name', 'offer_title', 'price_egp', 'quota_gb', 'validity_days', 'monthly_price', 'price_per_gb']].head()


# ---
# ## B1. Statistics
# ### B1.1 Preview of the Engineered Data
# First rows of the offers table after adding the new columns.


# In[102]:

# statistics

df.head()


# ### B1.2 Structure & Data Types
# Column names, data types and non-null counts of the offers table.


# In[104]:

df.info()


# ### B1.3 Missing Values
# Number and percentage of missing values per column (only columns with gaps are shown).
# > 💡 `speed_limit` is empty for mobile offers by design, since speed applies to home internet only. Missing quota or validity usually means a non-data offer (minutes, units).


# In[106]:

# missing values

miss = df.isna().sum().to_frame('missing')
miss['pct'] = (miss['missing'] / len(df) * 100).round(1)
miss[miss['missing'] > 0].sort_values('missing', ascending=False)


# ### B1.4 Offers by Provider
# Number and share of offers per provider.
# > ⚠️ This is the **number of offers listed**, not market share. One provider can have many plan variations.


# In[108]:

#Categorical columns
# Provider
c = df['provider_name'].value_counts().reindex(provider_order)
pd.DataFrame({'n': c, 'pct': (c / c.sum() * 100).round(1)})


# ### B1.5 Offers by Category
# Number and share of offers in each category.


# In[110]:

# Offer category
c = df['offer_category'].value_counts().reindex(category_order)
pd.DataFrame({'n': c, 'pct': (c / c.sum() * 100).round(1)})


# ### B1.6 Offers by Type
# Detailed breakdown of `offer_type`, the sub-categories inside each offer category.


# In[112]:

# Offer type
c = df['offer_type'].value_counts()
pd.DataFrame({'n': c, 'pct': (c / c.sum() * 100).round(1)})


# ### B1.7 Target Customer Groups
# Offers grouped by target customer: `home`, `mobile` or `specific segment` (the many rarely-used target values grouped together).


# In[114]:

# Target customer (grouped)
c = df['target_group'].value_counts()
pd.DataFrame({'n': c, 'pct': (c / c.sum() * 100).round(1)})


# ### B1.8 Offer Validity
# How many offers fall into each validity band (from 1 day or less up to annual).


# In[116]:

# Validity
c = df['validity_group'].value_counts().reindex(validity_order)
pd.DataFrame({'n': c, 'pct': (c / c.sum() * 100).round(1)})


# ### B1.9 Free Offers
# Counts offers with a price of 0 and lists them.


# In[118]:

# Free offers
print('Free offers:', df['is_free'].sum())
df.loc[df['is_free'], ['provider_name', 'offer_title', 'offer_type']]


# ### B1.10 Numeric Summary
# Count, mean, spread and quartiles for price, monthly price, quota, price per GB, speed and validity.
# > 💡 A mean far above the median means the data is **right-skewed** (a few very expensive offers), which is why log scales are used in the charts.


# In[120]:

# Numeric columns

df[['price_egp', 'monthly_price', 'quota_gb', 'price_per_gb', 'speed_limit', 'validity_days']].describe().round(2)


# ### B1.11 Offers by Provider and Category
# Which providers sell which kinds of offers.


# In[122]:

# ### 1.5 Offers by provider and category
pd.crosstab(df['provider_name'], df['offer_category']).reindex(provider_order)[category_order]


# ### B1.12 Price Statistics by Category
# Count, mean, median, spread, min and max of the offer price in each category.


# In[124]:

# Price statistics

# Price by category (raw price of the offer)
df.groupby('offer_category')['price_egp'].agg(['count', 'mean', 'median', 'std', 'min', 'max']).round(1).reindex(category_order)


# ### B1.13 Monthly Price by Provider
# Statistics of the **monthly price** for each provider (offers valid 28+ days only). This makes daily, monthly and annual offers comparable.


# In[126]:

# Monthly price by provider (offers valid 28+ days only)
df.groupby('provider_name')['monthly_price'].agg(['count', 'mean', 'median', 'std', 'min', 'max']).round(1).reindex(provider_order)


# ### B1.14 Median Monthly Price: Provider × Category
# Median is used instead of the mean because prices are skewed by a few expensive offers. This table is reused for a heatmap later.


# In[128]:

# Median monthly price: provider x category
mp = df.pivot_table(index='provider_name', columns='offer_category', values='monthly_price', aggfunc='median')
mp = mp.reindex(index=provider_order, columns=category_order).round(0)
mp


# ### B1.15 Mobile Data: Price per GB by Provider
# > 📝 **Method notes**
# > - Only offers valid **28+ days** are compared, because a daily pack and a monthly pack are not comparable.
# > - Orange quotas are written as *"Units or MBs"*, so they cannot be converted to GB and Orange is left out of the per-GB comparison.


# In[130]:

# Mobile Data: price per GB by provider
# Only offers valid 28+ days are compared (a daily pack and a monthly pack are not comparable).
# Orange quotas are written as 'Units or MBs', so they cannot be converted to GB and Orange is left out of the per-GB comparison.

md_df = df[(df['offer_category'] == 'Mobile Data') & (df['validity_days'] >= 28)]
md_df.groupby('provider_name')['price_per_gb'].agg(['count', 'mean', 'median', 'min', 'max']).round(1).reindex(provider_order)


# ### B1.16 Fixed Home: Monthly Price, Price per GB and Speed
# Median monthly price, median price per GB and median speed of home internet offers for each provider.


# In[132]:

# Fixed Home: price per GB and speed by provider

fh = df[df['offer_category'] == 'Fixed Home']
fh.groupby('provider_name')[['monthly_price', 'price_per_gb', 'speed_limit']].median().round(1).reindex(provider_order)


# ### B1.17 Fixed Home: Speeds Offered
# Number of offers at each speed (Mbps) for each provider.


# In[134]:

# Speed offered (Mbps)
pd.crosstab(fh['provider_name'], fh['speed_limit']).reindex(provider_order)


# ### B1.18 Best-Value Mobile Data Offers
# The 10 mobile data offers with the **lowest price per GB** (28+ day offers with at least 1 GB of data).


# In[136]:

# Best value offers

# 10 cheapest offers per GB in Mobile Data (28+ days, quota of at least 1 GB)
best = md_df[md_df['quota_gb'] >= 1].nsmallest(10, 'price_per_gb')
best[['provider_name', 'offer_title', 'price_egp', 'quota_gb', 'validity_days', 'price_per_gb']].round(2)


# ---
# ## B2. Charts
# ### B2.1 Missing Values Pattern
# Matrix of missing values across the key columns. White lines show missing cells, and the pattern shows which offers miss several fields together.


# In[138]:

# Charts
# Missing values pattern

msno.matrix(df[['price_egp', 'quota_amount', 'quota_unit', 'speed_limit', 'validity_days']], figsize=(10, 4))
plt.show()


# ### B2.2 Offers by Provider
# Number of offers listed for each provider.
# > ⚠️ Not market share. This is only the number of offers collected.


# In[140]:

# Offers by provider

plt.figure(figsize=(7, 4))
ax = sns.countplot(data=df, x='provider_name', order=provider_order, palette=provider_colors)
ax.bar_label(ax.containers[0])
plt.title('Number of Offers by Provider')
plt.xlabel('')
plt.show()


# ### B2.3 Offers by Category
# Number of offers in each category.


# In[142]:

# Offers by category

plt.figure(figsize=(7, 4))
ax = sns.countplot(data=df, x='offer_category', order=category_order, color='#4C72B0')
ax.bar_label(ax.containers[0])
plt.title('Number of Offers by Category')
plt.xlabel('')
plt.show()


# ### B2.4 Offers by Type
# Horizontal bar chart of the offer types, sorted from most to least common.


# In[144]:

# Offers by type

plt.figure(figsize=(8, 5))
order = df['offer_type'].value_counts().index
ax = sns.countplot(data=df, y='offer_type', order=order, color='#55A868')
ax.bar_label(ax.containers[0])
plt.title('Number of Offers by Type')
plt.ylabel('')
plt.show()


# ### B2.5 Offer Validity
# Number of offers in each validity band.


# In[146]:

# Offer validity

plt.figure(figsize=(8, 4))
ax = sns.countplot(data=df, x='validity_group', order=validity_order, color='#8172B2')
ax.bar_label(ax.containers[0])
plt.title('Offers by Validity Period')
plt.xlabel('')
plt.xticks(rotation=15)
plt.show()


# ### B2.6 Price Distribution (Log Scale)
# Histogram of offer prices on a **log scale**, because prices range from a few EGP to tens of thousands. The dashed line marks the median.


# In[148]:

# Price distribution (log scale)

plt.figure(figsize=(8, 4))
sns.histplot(df['price_egp'].dropna(), bins=30, log_scale=True, color='#4C72B0')
plt.axvline(df['price_egp'].median(), color='black', linestyle='--', label='median')
plt.title('Offer Price Distribution (EGP, log scale)')
plt.xlabel('Price (EGP)')
plt.legend()
plt.show()


# ### B2.7 Data Quota Distribution (Log Scale)
# Histogram of the data quota in GB on a log scale. The dashed line marks the median.


# In[150]:

# Data quota distribution (log scale)

plt.figure(figsize=(8, 4))
sns.histplot(df['quota_gb'].dropna(), bins=30, log_scale=True, color='#DD8452')
plt.axvline(df['quota_gb'].median(), color='black', linestyle='--', label='median')
plt.title('Data Quota Distribution (GB, log scale)')
plt.xlabel('Quota (GB)')
plt.legend()
plt.show()


# ### B2.8 Internet Speed
# Number of offers at each speed in Mbps (home internet offers only).


# In[152]:

# Internet speed (Fixed Home and Home Wireless)

plt.figure(figsize=(8, 4))
ax = sns.countplot(data=df.dropna(subset=['speed_limit']), x='speed_limit', color='#C44E52')
ax.bar_label(ax.containers[0])
plt.title('Offers by Speed (Mbps)')
plt.xlabel('Speed (Mbps)')
plt.show()


# ### B2.9 Price by Category
# Boxplot of offer prices for each category on a log scale. The box shows the middle 50% of prices and the dots show outliers.


# In[154]:

# Price by category

plt.figure(figsize=(8, 5))
sns.boxplot(data=df, x='offer_category', y='price_egp', order=category_order, color='#4C72B0')
plt.yscale('log')
plt.title('Offer Price by Category (log scale)')
plt.xlabel('')
plt.ylabel('Price (EGP)')
plt.show()


# ---
# ## B3. Comparisons
# ### B3.1 Offers by Provider and Category
# Grouped bars showing the mix of categories inside each provider's portfolio.


# In[156]:

# Comparisons
# Offers by provider and category

plt.figure(figsize=(9, 5))
sns.countplot(data=df, x='provider_name', hue='offer_category', order=provider_order, hue_order=category_order)
plt.title('Offers by Provider and Category')
plt.xlabel('')
plt.legend(title='')
plt.show()


# ### B3.2 Median Monthly Price Heatmap
# Provider × category map of median monthly prices. Darker colour means higher price.


# In[158]:

# Median monthly price: provider x category

plt.figure(figsize=(8, 4.5))
sns.heatmap(mp, annot=True, fmt='.0f', cmap='YlOrRd')
plt.title('Median Monthly Price (EGP)')
plt.xlabel('')
plt.ylabel('')
plt.show()


# ### B3.3 Monthly Price by Provider
# Boxplot of monthly prices per provider (offers valid 28+ days, log scale).


# In[160]:

# Monthly price by provider

plt.figure(figsize=(9, 5))
sns.boxplot(data=df, x='provider_name', y='monthly_price', order=provider_order, palette=provider_colors)
plt.yscale('log')
plt.title('Monthly Price by Provider (offers valid 28+ days, log scale)')
plt.xlabel('')
plt.ylabel('Monthly price (EGP)')
plt.show()


# ### B3.4 Mobile Data: Price per GB by Provider
# Boxplot with individual offers (dots) on a log scale. **Lower = better value.**
# > 📝 Monthly offers only. Orange is not shown because its quotas cannot be converted to GB.


# In[162]:

# Mobile Data: price per GB by provider

plt.figure(figsize=(9, 5))
sns.boxplot(data=md_df, x='provider_name', y='price_per_gb', order=provider_order, palette=provider_colors)
sns.stripplot(data=md_df, x='provider_name', y='price_per_gb', order=provider_order, color='black', alpha=0.3, size=3)
plt.yscale('log')
plt.title('Mobile Data (28+ days) - Price per GB (log scale)')
plt.xlabel('')
plt.ylabel('EGP per GB')
plt.show()


# ### B3.5 Fixed Home: Price per GB by Provider
# Value-for-data comparison of home internet offers. **Lower = better value.**


# In[164]:

# Fixed Home: price per GB by provider

plt.figure(figsize=(9, 5))
sns.boxplot(data=fh, x='provider_name', y='price_per_gb', order=provider_order, palette=provider_colors)
sns.stripplot(data=fh, x='provider_name', y='price_per_gb', order=provider_order, color='black', alpha=0.3, size=3)
plt.title('Fixed Home - Price per GB')
plt.xlabel('')
plt.ylabel('EGP per GB')
plt.show()


# ### B3.6 Speed Offered by Provider
# Heatmap of the number of offers at each speed (Mbps) for each provider. It shows who focuses on which speed tier.


# In[166]:

# Speed offered by provider

speed_tab = pd.crosstab(df['provider_name'], df['speed_limit']).reindex(provider_order)

plt.figure(figsize=(9, 4))
sns.heatmap(speed_tab, annot=True, fmt='d', cmap='Blues')
plt.title('Number of Offers by Speed (Mbps) and Provider')
plt.xlabel('Speed (Mbps)')
plt.ylabel('')
plt.show()


# ### B3.7 Fixed Home: Monthly Price by Speed 🖱️ *Interactive*
# Each dot is an offer, coloured by provider. Hover to see the offer title and its data quota.
# > 💡 **Look for:** does a higher speed really cost more, and which provider is cheaper at the same speed?


# In[168]:

# Fixed Home: speed vs monthly price

fig = px.strip(fh, x='speed_limit', y='monthly_price', color='provider_name',
               color_discrete_map=provider_colors, hover_data=['offer_title', 'quota_gb'],
               category_orders={'provider_name': provider_order},
               title='Fixed Home - Monthly Price by Speed (Mbps)')
fig.show()


# ### B3.8 Price vs Data Quota 🖱️ *Interactive*
# Scatter plot on log-log axes. Colour = provider, shape = offer category. Hover for the offer title and validity.
# > 💡 A tight upward pattern means price is mostly explained by the quota. Points far **below** the pattern are good-value offers.


# In[170]:

# Price vs data quota (all data offers)

d = df.dropna(subset=['quota_gb', 'price_egp'])
d = d[d['price_egp'] > 0]

fig = px.scatter(d, x='quota_gb', y='price_egp', color='provider_name', symbol='offer_category',
                 color_discrete_map=provider_colors, hover_data=['offer_title', 'validity_days'],
                 log_x=True, log_y=True, title='Price vs Data Quota (log-log)')
fig.show()


# ### B3.9 Correlation Between Numeric Variables (Spearman)
# Rank-based correlation between price, quota, speed and validity. Spearman is used because the data is skewed and not linear.
# > 💡 The closer to **+1**, the more the two variables rise together.


# In[172]:

# Correlation between numeric columns (Spearman)

num_cols = ['price_egp', 'quota_gb', 'speed_limit', 'validity_days']
corr = df[num_cols].corr(method='spearman').round(2)

plt.figure(figsize=(6, 4.5))
sns.heatmap(corr, annot=True, cmap='coolwarm', vmin=-1, vmax=1)
plt.title('Spearman Correlation')
plt.show()


# ---
# ## 🏁 Key Findings
# *Based on the outputs of this notebook. Re-check these points if the data changes.*
# 
# **📋 Survey**
# - **Price is the weakest-rated aspect** (mean 2.56 / 5) while being the **second most important** factor. It is the biggest gap between importance and satisfaction.
# - **Network** is ranked first most often (mean rank 1.88).
# - **WE has the lowest score in every rating category** (Overall Satisfaction 2.08, compared with 3.00 to 3.30 for the other providers).
# 
# **🏷️ Offers**
# - **Fixed Home** median monthly price: WE 835 EGP and Orange 770 EGP, against Vodafone 295 EGP and Etisalat 250 EGP.
# - **Mobile Data** (28+ day offers) median price per GB: WE about 14.6 EGP, Vodafone about 17.1 EGP and Etisalat about 21.3 EGP.
# - Price is strongly tied to **quota** (Spearman 0.91) and **validity** (0.80), and less to **speed** (0.36).
# 
# **⚠️ Limitations**
# - Etisalat has only 9 survey respondents, so its results are indicative only.
# - WE accounts for more than half of the listed offers, so offer counts are not market share.
# - Some respondents repeated ranks in the preference question.
# - Orange mobile quotas could not be converted to GB.


# In[174]:


