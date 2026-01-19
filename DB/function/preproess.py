import csv

input_file = "cities_kr.csv"     # 원본 csv 파일 이름
output_file = "output.csv"   # 컨펌된 결과 저장할 파일

confirmed_rows = []

with open(input_file, "r", encoding="utf-8") as f:
    reader = csv.reader(f)
    header = next(reader)  # 헤더 저장

    print("=== CSV 컨펌 시작 ===")
    for row in reader:
        print("\n현재 행:")
        print(row)

        ans = input("이 행을 포함하시겠습니까? (Y/N, Enter=Y): ").strip().lower()

        if ans in ["y", "yes"]:
            confirmed_rows.append(row)
            print("✅ 포함됨")
        else:
            print("❌ 제외됨")

# 결과 저장
with open(output_file, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(header)
    writer.writerows(confirmed_rows)

print("\n=== 완료되었습니다! ===")
print(f"총 {len(confirmed_rows)}개의 행이 '{output_file}' 에 저장되었습니다.")
