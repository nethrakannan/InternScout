
from src.agent import run_agent


def main():
    print("====================================")
    print("         Welcome to InternScout")
    print("====================================")

    print("\nEnter public internship webpage URLs.")
    print("Enter one URL at a time.")
    print("Type 'done' when you have finished.\n")

    urls = []

    while len(urls) < 10:
        url = input("Enter webpage URL (or 'done'): ").strip()

        if url.lower() == "done":
            break

        if url:
            urls.append(url)

    if not urls:
        print("\nNo URLs provided. Exiting.")
        return

    print("\nInternScout is researching the webpages...")

    internships = run_agent(urls)

    print("\n====================================")
    print("           SEARCH RESULTS")
    print("====================================")

    if internships:
        for number, internship in enumerate(internships, start=1):
            print(f"\n{number}. {internship['title']}")
            print(f"   Company: {internship['company']}")
            print(f"   Location: {internship['location']}")
            print(f"   Stipend: {internship['stipend']}")
            print(f"   Fee status: {internship['fee_status']}")
            print(f"   Source: {internship['source_url']}")

        print("\nResults saved in data/results.csv")

    else:
        print("\nNo internship records were extracted.")
        print("Try other public internship webpages.")


if __name__ == "__main__":
    main()
