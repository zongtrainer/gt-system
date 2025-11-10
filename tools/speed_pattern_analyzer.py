#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import csv
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

class SpeedPatternAnalyzer:
    def __init__(self, log_dir='/home/mgt/worklog/speed_logs/'):
        """컨베이어 속도 패턴 분석 클래스"""
        self.log_dir = log_dir
        self.pattern_file = os.path.join(log_dir, 'speed_patterns.json')
        self.hourly_patterns = {}
        self.daily_patterns = {}
        self.speed_changes = []
        
        # 결과 디렉토리 생성
        self.results_dir = os.path.join(log_dir, 'analysis_results')
        if not os.path.exists(self.results_dir):
            os.makedirs(self.results_dir)
    
    def load_logs(self, days=7):
        """지정된 일수만큼의 로그 파일 로드"""
        data_frames = []
        today = datetime.now().date()
        
        print(f"Loading logs for the past {days} days...")
        
        for i in range(days):
            log_date = (today - timedelta(days=i)).strftime("%Y%m%d")
            log_file = os.path.join(self.log_dir, f'speed_log_{log_date}.csv')
            
            if os.path.exists(log_file):
                try:
                    df = pd.read_csv(log_file)
                    df['date'] = log_date
                    data_frames.append(df)
                    print(f"  ✓ Loaded {log_file}: {len(df)} records")
                except Exception as e:
                    print(f"  ✗ Error loading {log_file}: {e}")
        
        if not data_frames:
            print("No data available for analysis")
            return None
        
        # 모든 데이터 결합
        all_data = pd.concat(data_frames)
        print(f"Total records loaded: {len(all_data)}")
        return all_data
    
    def analyze_hourly_patterns(self, data):
        """시간대별 평균 속도 패턴 분석"""
        print("Analyzing hourly speed patterns...")
        
        # 시간대별 속도 통계
        hourly_stats = data.groupby('hour')['filtered_speed'].agg(['mean', 'std', 'count']).reset_index()
        
        # 결과 저장
        for _, row in hourly_stats.iterrows():
            hour_key = str(int(row['hour']))
            self.hourly_patterns[hour_key] = {
                'mean': round(row['mean'], 2),
                'std': round(row['std'], 2) if not np.isnan(row['std']) else 0.2,
                'count': int(row['count']),
                'last_updated': datetime.now().strftime("%Y-%m-%d")
            }
        
        print("Hourly pattern analysis completed")
        return hourly_stats
    
    def analyze_daily_patterns(self, data):
        """일별 패턴 분석"""
        print("Analyzing daily speed patterns...")
        
        # 날짜 형식 변환
        if 'timestamp' in data.columns:
            data['datetime'] = pd.to_datetime(data['timestamp'])
            data['day_of_week'] = data['datetime'].dt.dayofweek
            
            # 요일별 속도 통계
            daily_stats = data.groupby('day_of_week')['filtered_speed'].agg(['mean', 'std', 'count']).reset_index()
            
            # 결과 저장
            days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            for _, row in daily_stats.iterrows():
                day_idx = int(row['day_of_week'])
                day_name = days[day_idx]
                self.daily_patterns[day_name] = {
                    'mean': round(row['mean'], 2),
                    'std': round(row['std'], 2) if not np.isnan(row['std']) else 0.2,
                    'count': int(row['count']),
                    'last_updated': datetime.now().strftime("%Y-%m-%d")
                }
        
        print("Daily pattern analysis completed")
        return daily_stats if 'timestamp' in data.columns else None
    
    def analyze_speed_changes(self, data):
        """속도 변화 패턴 분석"""
        print("Analyzing speed change patterns...")
        
        # 데이터 정렬
        data = data.sort_values(['date', 'timestamp'])
        
        # 속도 변화 감지
        data['prev_speed'] = data['filtered_speed'].shift(1)
        data['speed_change'] = data['filtered_speed'] - data['prev_speed']
        data['significant_change'] = abs(data['speed_change']) > 0.1
        
        # 유의미한 변화만 필터링
        significant_changes = data[data['significant_change'] == True].copy()
        
        # 가속/감속 분류
        accelerations = significant_changes[significant_changes['speed_change'] > 0]
        decelerations = significant_changes[significant_changes['speed_change'] < 0]
        
        # 결과 저장
        self.speed_changes = {
            'total_changes': len(significant_changes),
            'accelerations': len(accelerations),
            'decelerations': len(decelerations),
            'avg_acceleration': round(accelerations['speed_change'].mean(), 3) if len(accelerations) > 0 else 0,
            'avg_deceleration': round(decelerations['speed_change'].mean(), 3) if len(decelerations) > 0 else 0
        }
        
        print("Speed change analysis completed")
        return self.speed_changes
    
    def save_patterns(self):
        """분석된 패턴 저장"""
        patterns = {
            'hourly': self.hourly_patterns,
            'daily': self.daily_patterns,
            'speed_changes': self.speed_changes,
            'last_updated': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        try:
            with open(self.pattern_file, 'w') as f:
                json.dump(patterns, f, indent=4)
            print(f"Speed patterns saved to {self.pattern_file}")
            return True
        except Exception as e:
            print(f"Error saving speed patterns: {e}")
            return False
    
    def generate_report(self, data, hourly_stats=None, daily_stats=None):
        """분석 결과 리포트 생성"""
        print("Generating analysis report...")
        
        # 결과 파일 경로
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = os.path.join(self.results_dir, f'speed_analysis_{timestamp}.html')
        
        # 기본 통계
        stats = {
            'total_records': len(data),
            'date_range': f"{data['date'].min()} to {data['date'].max()}",
            'avg_speed': round(data['filtered_speed'].mean(), 2),
            'min_speed': round(data['filtered_speed'].min(), 2),
            'max_speed': round(data['filtered_speed'].max(), 2)
        }
        
        # 그래프 생성
        self.create_visualizations(data, timestamp)
        
        # HTML 리포트 생성
        with open(report_file, 'w') as f:
            f.write(f"""
            <html>
            <head>
                <title>Conveyor Speed Analysis Report</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 20px; }}
                    h1 {{ color: #2c3e50; }}
                    h2 {{ color: #3498db; }}
                    table {{ border-collapse: collapse; width: 100%; }}
                    th, td {{ text-align: left; padding: 8px; }}
                    tr:nth-child(even) {{ background-color: #f2f2f2; }}
                    th {{ background-color: #3498db; color: white; }}
                    .graph {{ margin: 20px 0; }}
                </style>
            </head>
            <body>
                <h1>Conveyor Speed Analysis Report</h1>
                <p>Generated on: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
                
                <h2>Basic Statistics</h2>
                <table>
                    <tr><th>Metric</th><th>Value</th></tr>
                    <tr><td>Total Records</td><td>{stats['total_records']}</td></tr>
                    <tr><td>Date Range</td><td>{stats['date_range']}</td></tr>
                    <tr><td>Average Speed</td><td>{stats['avg_speed']} m/min</td></tr>
                    <tr><td>Minimum Speed</td><td>{stats['min_speed']} m/min</td></tr>
                    <tr><td>Maximum Speed</td><td>{stats['max_speed']} m/min</td></tr>
                </table>
                
                <h2>Hourly Speed Patterns</h2>
                <p>The following graph shows the average conveyor speed by hour of day:</p>
                <div class="graph">
                    <img src="hourly_pattern_{timestamp}.png" alt="Hourly Speed Pattern" width="800">
                </div>
                
                <h2>Speed Change Analysis</h2>
                <table>
                    <tr><th>Metric</th><th>Value</th></tr>
                    <tr><td>Total Significant Changes</td><td>{self.speed_changes['total_changes']}</td></tr>
                    <tr><td>Acceleration Events</td><td>{self.speed_changes['accelerations']}</td></tr>
                    <tr><td>Deceleration Events</td><td>{self.speed_changes['decelerations']}</td></tr>
                    <tr><td>Average Acceleration</td><td>{self.speed_changes['avg_acceleration']} m/min</td></tr>
                    <tr><td>Average Deceleration</td><td>{self.speed_changes['avg_deceleration']} m/min</td></tr>
                </table>
                
                <h2>Speed Distribution</h2>
                <div class="graph">
                    <img src="speed_distribution_{timestamp}.png" alt="Speed Distribution" width="800">
                </div>
                
                <h2>Daily Speed Patterns</h2>
                <div class="graph">
                    <img src="daily_pattern_{timestamp}.png" alt="Daily Speed Pattern" width="800">
                </div>
            </body>
            </html>
            """)
        
        print(f"Analysis report generated: {report_file}")
        return report_file
    
    def create_visualizations(self, data, timestamp):
        """분석 시각화 생성"""
        # 1. 시간대별 속도 패턴
        plt.figure(figsize=(12, 6))
        hourly_avg = data.groupby('hour')['filtered_speed'].mean()
        hourly_std = data.groupby('hour')['filtered_speed'].std()
        
        plt.plot(hourly_avg.index, hourly_avg.values, 'o-', linewidth=2)
        plt.fill_between(hourly_avg.index, 
                         hourly_avg.values - hourly_std.values, 
                         hourly_avg.values + hourly_std.values, 
                         alpha=0.2)
        
        plt.title('Average Conveyor Speed by Hour of Day')
        plt.xlabel('Hour')
        plt.ylabel('Speed (m/min)')
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.xticks(range(0, 24))
        plt.savefig(os.path.join(self.results_dir, f'hourly_pattern_{timestamp}.png'))
        
        # 2. 속도 분포
        plt.figure(figsize=(12, 6))
        data['filtered_speed'].hist(bins=30, alpha=0.7)
        plt.title('Conveyor Speed Distribution')
        plt.xlabel('Speed (m/min)')
        plt.ylabel('Frequency')
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.savefig(os.path.join(self.results_dir, f'speed_distribution_{timestamp}.png'))
        
        # 3. 요일별 패턴 (가능한 경우)
        try:
            if 'timestamp' in data.columns:
                plt.figure(figsize=(12, 6))
                data['datetime'] = pd.to_datetime(data['timestamp'])
                data['day_of_week'] = data['datetime'].dt.dayofweek
                
                daily_avg = data.groupby('day_of_week')['filtered_speed'].mean()
                daily_std = data.groupby('day_of_week')['filtered_speed'].std()
                
                days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
                plt.bar(days, daily_avg.values, yerr=daily_std.values, alpha=0.7)
                
                plt.title('Average Conveyor Speed by Day of Week')
                plt.xlabel('Day')
                plt.ylabel('Speed (m/min)')
                plt.grid(True, linestyle='--', alpha=0.7)
                plt.savefig(os.path.join(self.results_dir, f'daily_pattern_{timestamp}.png'))
        except Exception as e:
            print(f"Could not create daily pattern visualization: {e}")

def main():
    """메인 함수"""
    analyzer = SpeedPatternAnalyzer()
    
    # 데이터 로드
    data = analyzer.load_logs(days=7)
    if data is None:
        print("No data available. Exiting.")
        return
    
    # 패턴 분석
    hourly_stats = analyzer.analyze_hourly_patterns(data)
    daily_stats = analyzer.analyze_daily_patterns(data)
    analyzer.analyze_speed_changes(data)
    
    # 결과 저장
    analyzer.save_patterns()
    
    # 리포트 생성
    analyzer.generate_report(data, hourly_stats, daily_stats)
    print("Analysis completed successfully!")

if __name__ == "__main__":
    main() 