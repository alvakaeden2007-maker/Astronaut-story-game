// Runs conversations from a dialogue Data Table. The game logic lives here; your UI widget only
// listens to OnLine / OnEnded, shows the text and choices, and calls Advance() / Choose(i).

#pragma once

#include "CoreMinimal.h"
#include "DialogueTypes.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "DialogueSubsystem.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnDialogueLine, const FDialogueRow&, Row, const TArray<FDialogueChoice>&, Choices);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnDialogueEnded);

UCLASS()
class STORYGAME_API UDialogueSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	/** Begin a conversation at StartRow. Returns false if the table or row is missing. */
	UFUNCTION(BlueprintCallable, Category = "Story|Dialogue")
	bool StartDialogue(UDataTable* Table, FName StartRow, AActor* Speaker);

	/** Continue to the next line (does nothing while choices are on screen). */
	UFUNCTION(BlueprintCallable, Category = "Story|Dialogue")
	void Advance();

	/** Pick one of the choices passed with the last OnLine. */
	UFUNCTION(BlueprintCallable, Category = "Story|Dialogue")
	void Choose(int32 ChoiceIndex);

	UFUNCTION(BlueprintCallable, Category = "Story|Dialogue")
	void EndDialogue();

	UFUNCTION(BlueprintPure, Category = "Story|Dialogue")
	bool IsActive() const { return CurrentTable != nullptr; }

	UFUNCTION(BlueprintPure, Category = "Story|Dialogue")
	bool HasChoices() const { return CurrentChoices.Num() > 0; }

	UFUNCTION(BlueprintPure, Category = "Story|Dialogue")
	AActor* GetSpeaker() const { return CurrentSpeaker.Get(); }

	/** Line text, speaker and the choices available right now (flag requirements applied). */
	UPROPERTY(BlueprintAssignable, Category = "Story|Dialogue")
	FOnDialogueLine OnLine;

	UPROPERTY(BlueprintAssignable, Category = "Story|Dialogue")
	FOnDialogueEnded OnEnded;

private:
	void GoTo(FName Row);

	UPROPERTY()
	TObjectPtr<UDataTable> CurrentTable;

	TWeakObjectPtr<AActor> CurrentSpeaker;
	FName CurrentRow;
	TArray<FDialogueChoice> CurrentChoices;
};
